#!/usr/bin/env python3
"""Assemble the nine exact release files from two fully verified native builds."""

import argparse
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory

from common import (ARCH, NAME, TARGETS, checked_file, load_build, load_lock, package_info,
                    package_name, read_json, require, sha256, write_json)


def inspect_sbom(path, build, manifest):
    document = read_json(path)
    require(document["spdxVersion"].startswith("SPDX-2."), f"invalid SPDX: {path}")
    go_info = checked_file(build / "go-build-info.txt", manifest["build"]["go_build_info_sha256"])
    modules = {tuple(parts[1:3]) for line in go_info.read_text().splitlines()
               if (parts := line.split()) and parts[0] == "dep"}
    observed = {(package["name"], package.get("versionInfo")) for package in document["packages"]}
    absent = modules - observed
    require(modules and not absent, f"SBOM missing Go modules: {sorted(absent)}")
    return len(modules)


def collect_arch(source, stage, args, lock, arch):
    build = source / "build" / f"linux-{arch}"
    manifest = load_build(build, args.lock)
    record = manifest["packaging"]
    require(record["commit"] == args.commit and (args.allow_dirty or record["dirty"] is False),
            f"packaging commit mismatch or dirty build: {arch}")
    tests = manifest["tests"]
    require(tests["arch"] == arch and tests["upstream_unit"] == tests["binary_smoke"] == "pass",
            f"missing native build and tests: {arch}")
    checked_file(build / "upstream-unit.jsonl", tests["upstream_unit_sha256"])
    info = package_info(lock)
    binary_hash = manifest["binary"]["sha256"]
    package_dir = source / "packages"
    expected = {package_name(fmt, info, arch) for fmt in ("deb", "rpm")}
    packages = {}
    for fmt in ("deb", "rpm"):
        filename = package_name(fmt, info, arch)
        metadata = read_json(package_dir / "metadata" / (filename + ".json"))
        exact_fields = {
            "schema_version": 1, "format": fmt, "filename": filename, "arch": arch,
            "package": info, "test_upgrade": False, "builder": lock["builders"][fmt],
            "binary_sha256": binary_hash, "packaging": record,
            "build_manifest_sha256": sha256(build / "build-manifest.json"),
            "lock_sha256": sha256(args.lock),
        }
        require(all(metadata[key] == value for key, value in exact_fields.items()),
                f"metadata mismatch: {filename}")
        source_file = checked_file(package_dir / filename, metadata["sha256"])
        shutil.copyfile(source_file, stage / filename)
        require(sha256(stage / filename) == metadata["sha256"], f"package changed while copying: {filename}")
        packages[fmt] = metadata

    require({path.name for path in package_dir.iterdir() if path.name != "metadata"} == expected,
            f"unexpected package files for {arch}")
    require({path.name for path in (package_dir / "metadata").glob("*.json")}
            == {name + ".json" for name in expected}, f"unexpected package records for {arch}")
    sbom_name = f"sbom-linux-{arch}.spdx.json"
    sbom_dir = source / "sbom"
    require({path.name for path in sbom_dir.iterdir()} == {sbom_name}, f"unexpected SBOM files for {arch}")
    shutil.copyfile(sbom_dir / sbom_name, stage / sbom_name)
    module_count = inspect_sbom(stage / sbom_name, build, manifest)
    reports = []
    reports_dir = source / "reports"
    require({path.name for path in reports_dir.iterdir()} == {f"{target}-{arch}.json" for target in TARGETS},
            f"incomplete or unexpected target reports for {arch}")
    for target in TARGETS:
        fmt = "deb" if target.startswith("ubuntu-") else "rpm"
        report = read_json(reports_dir / f"{target}-{arch}.json")
        reference = {
            "schema_version": 1, "target": target, "arch": arch, "native": True, "result": "pass",
            "format": fmt, "image": lock["targets"][target], "lock_sha256": sha256(args.lock),
            "package": packages[fmt]["filename"], "package_sha256": packages[fmt]["sha256"],
            "binary_sha256": binary_hash, "packaging": record,
        }
        require(all(report[key] == value for key, value in reference.items()) and report["kernel"]
                and all(report["tests"].get(f"AC{number:02d}") == "pass" for number in range(7, 12)),
                f"unverified matrix result: {target}-{arch}")
        reports.append(report)
    sbom = {"filename": sbom_name, "sha256": sha256(stage / sbom_name), "binary_sha256": binary_hash,
            "syft": lock["sbom"], "linked_go_modules": module_count}
    return {"build": manifest, "packages": packages, "sbom": sbom}, reports


def assemble(args):
    require(not args.output.exists() and not args.output.is_symlink(), f"output already exists: {args.output}")
    lock = load_lock(args.lock)
    info = package_info(lock)
    publisher_tag = f"{lock['upstream']['tag']}-{info['revision']}"
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=args.output.parent) as tmp:
        stage = Path(tmp) / "release"
        stage.mkdir()
        builds, results = {}, []
        for arch in ARCH:
            builds[arch], reports = collect_arch(getattr(args, arch), stage, args, lock, arch)
            results.extend(reports)
        write_json(stage / "build-info.json", {
            "schema_version": 1, "upstream": lock["upstream"], "packaging_commit": args.commit,
            "publisher_tag": publisher_tag, "lock_sha256": sha256(args.lock), "builds": builds,
            "runtime_dependencies": ["ca-certificates"],
        })
        write_json(stage / "test-report.json", {
            "schema_version": 1, "publisher_tag": publisher_tag, "packaging_commit": args.commit,
            "unit": {arch: builds[arch]["build"]["tests"] for arch in ARCH}, "matrix": results,
            "AC15": {"result": "not-run", "reason": "attestation happens after assembly"},
            "AC16": {"result": "not-run", "reason": "public asset verification happens after assembly"},
            "kubelet_ecr_integration": {"result": "not-run",
                                        "reason": "requires a kubelet node with private ECR access"},
        })
        payload = sorted(stage.iterdir())
        require(len(payload) == 8, "unexpected release asset count")
        with (stage / "SHA256SUMS").open("w") as sums:
            for path in payload:
                sums.write(f"{sha256(path)}  {path.name}\n")
        for line in (stage / "SHA256SUMS").read_text().splitlines():
            digest, name = line.split("  ")
            checked_file(stage / name, digest)
        stage.rename(args.output)


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--lock", type=Path, default=Path("upstream.lock.json"))
parser.add_argument("--amd64", type=Path, required=True, help="artifact directory from the native AMD64 job")
parser.add_argument("--arm64", type=Path, required=True, help="artifact directory from the native ARM64 job")
parser.add_argument("--commit", required=True)
parser.add_argument("--output", type=Path, default=Path("output/release"))
parser.add_argument("--allow-dirty", action="store_true", help="allow local draft assets from uncommitted changes")
try:
    assemble(parser.parse_args())
except (OSError, KeyError, TypeError, ValueError, AttributeError) as error:
    parser.exit(1, f"{error}\n")
