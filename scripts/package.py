#!/usr/bin/env python3
"""Build a package from a verified binary and write its provenance next to it."""

import argparse
import fcntl
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from common import (LICENSES, NAME, checked_file, load_build, load_lock, package_name,
                    require, sha256, write_json)

ROOT = Path(__file__).resolve().parents[1]


def build(args, manifest, lock):
    arch = manifest["platform"]["goarch"]
    info = manifest["package"]
    fmt = args.format
    revision = info["revision"] + int(args.test_upgrade)
    filename = package_name(fmt, info, arch, revision)
    output = args.output.resolve()
    metadata = output / "metadata"
    metadata.mkdir(parents=True, exist_ok=True)
    destination = output / filename
    record = metadata / (filename + ".json")
    with (metadata / ".lock").open("a") as guard, TemporaryDirectory(dir=output) as tmp:
        fcntl.flock(guard, fcntl.LOCK_EX)
        require(not destination.exists() and not record.exists(), f"output already exists: {filename}")
        fcntl.flock(guard, fcntl.LOCK_UN)
        work = Path(tmp)
        payload = work / "input"
        (payload / "upstream-licenses").mkdir(parents=True)
        shutil.copyfile(args.input / NAME, payload / NAME)
        checked_file(payload / NAME, manifest["binary"]["sha256"])
        for name in LICENSES:
            path = payload / "upstream-licenses" / name
            shutil.copyfile(args.input / "upstream-licenses" / name, path)
            checked_file(path, manifest["licenses"][name])
        exported = work / "exported"
        build_args = {
            "BUILDER_IMAGE": lock["builders"][fmt],
            "PACKAGE_VERSION": info["version"],
            "PACKAGE_REVISION": revision,
            "PACKAGE_MAINTAINER": info["maintainer"],
            "SOURCE_DATE_EPOCH": lock["upstream"]["source_date_epoch"],
            f"{fmt.upper()}_ARCH": manifest["platform"][f"{fmt}_arch"],
        }
        command = ["docker", "buildx", "build", "--file", str(ROOT / f"Dockerfile-{fmt}"),
                   "--platform", f"linux/{arch}", "--build-context", f"payload={payload}",
                   "--output", f"type=local,dest={exported}"]
        for key, value in build_args.items():
            command.extend(("--build-arg", f"{key}={value}"))
        subprocess.run([*command, str(ROOT)], check=True)
        archive = exported / filename
        stage_record = work / "package.json"
        write_json(stage_record, {
            "schema_version": 1, "filename": filename, "format": fmt, "arch": arch,
            "package": {**info, "revision": revision}, "test_upgrade": args.test_upgrade,
            "builder": lock["builders"][fmt], "builder_tool": (exported / "tool-version.txt").read_text().splitlines()[0],
            "binary_sha256": manifest["binary"]["sha256"], "sha256": sha256(archive),
            "build_manifest_sha256": sha256(args.input / "build-manifest.json"),
            "lock_sha256": manifest["lock"]["sha256"], "packaging": manifest["packaging"],
        })
        fcntl.flock(guard, fcntl.LOCK_EX)
        require(not destination.exists() and not record.exists(), f"output already exists: {filename}")
        stage_record.rename(record)
        try:
            archive.rename(destination)
        except OSError:
            record.unlink()
            raise
    print(destination)


def main():
    fmt = sys.argv[1]
    parser = argparse.ArgumentParser(prog=f"build-{fmt}.sh", description=__doc__)
    parser.add_argument("--input", type=Path, required=True, help="binary build output directory")
    parser.add_argument("--output", type=Path, default=Path("output/packages"))
    parser.add_argument("--test-upgrade", action="store_true", help="build the private N+1 lifecycle fixture")
    args = parser.parse_args(sys.argv[2:])
    args.format = fmt
    lock_path = args.input / "upstream.lock.json"
    try:
        lock = load_lock(lock_path)
        manifest = load_build(args.input, lock_path)
    except (OSError, KeyError, TypeError, ValueError, AttributeError) as error:
        parser.error(str(error))
    try:
        build(args, manifest, lock)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
