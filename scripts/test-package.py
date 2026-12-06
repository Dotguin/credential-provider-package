#!/usr/bin/env python3
"""Install a release candidate and exercise its lifecycle on one native target."""

import argparse
import platform
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from common import (ARCH, TARGETS, checked_file, load_lock, package_info, package_name,
                    read_json, require, sha256, write_json)

ROOT = Path(__file__).resolve().parents[1]


def test(args, lock, report):
    arch, fmt = args.arch, report["format"]
    expected_machines = {"amd64": {"x86_64", "amd64"}, "arm64": {"aarch64", "arm64"}}
    docker_machine = subprocess.check_output(["docker", "info", "--format", "{{.Architecture}}"],
                                             text=True).strip()
    require(platform.machine() in expected_machines[arch] and docker_machine in expected_machines[arch],
            f"native {arch} runner and Docker daemon required")
    info = package_info(lock)
    revision = info["revision"]
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        packages = work / "packages"
        packages.mkdir()
        records = []
        for stage, directory, delta in (("current", args.input, 0), ("upgrade", args.fixtures, 1)):
            filename = package_name(fmt, info, arch, revision + delta)
            record = read_json(directory / "metadata" / (filename + ".json"))
            require(record["arch"] == arch and record["format"] == fmt and record["filename"] == filename
                    and record["test_upgrade"] is bool(delta), f"invalid metadata for {filename}")
            require(record["package"] == {**info, "revision": revision + delta}, f"invalid revision for {filename}")
            require(record["lock_sha256"] == report["lock_sha256"], f"lock mismatch for {filename}")
            source = checked_file(directory / filename, record["sha256"])
            shutil.copyfile(source, packages / f"{stage}.{fmt}")
            records.append(record)
        current, upgrade = records
        for field in ("binary_sha256", "build_manifest_sha256", "packaging"):
            require(current[field] == upgrade[field], f"upgrade fixture has mismatched {field}")

        report.update({"package": current["filename"], "package_sha256": current["sha256"],
                       "binary_sha256": current["binary_sha256"], "packaging": current["packaging"],
                       "native": True, "runner_machine": platform.machine(), "docker_machine": docker_machine})
        destination = work / "results"
        build_args = {
            "TARGET_IMAGE": report["image"], "FORMAT": fmt,
            "EXPECTED_MACHINE": platform.machine(),
            "EXPECTED_VERSION": f"{info['version']}-{revision}",
            "EXPECTED_UPGRADE": f"{info['version']}-{revision + 1}",
            "BINARY_SHA256": current["binary_sha256"],
        }
        command = ["docker", "buildx", "build", "--no-cache-filter", "verify",
                   "--file", str(ROOT / "Dockerfile-test"), "--platform", f"linux/{arch}",
                   "--build-context", f"packages={packages}", "--output", f"type=local,dest={destination}"]
        for key, value in build_args.items():
            command.extend(("--build-arg", f"{key}={value}"))
        subprocess.run([*command, str(ROOT)], check=True)
        report.update({"kernel": (destination / "kernel").read_text().strip(),
                       "os_release": (destination / "os-release").read_text().strip()})
        report["tests"] = dict.fromkeys(("AC07", "AC08", "AC09", "AC10", "AC11"), "pass")


def main():
    parser = argparse.ArgumentParser(prog="test-package.sh", description=__doc__)
    parser.add_argument("--lock", type=Path, default=ROOT / "upstream.lock.json")
    parser.add_argument("--arch", choices=ARCH, required=True)
    parser.add_argument("--target", choices=TARGETS, required=True)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--fixtures", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=Path("output/reports"))
    args = parser.parse_args()
    try:
        lock = load_lock(args.lock)
    except (OSError, KeyError, TypeError, ValueError, AttributeError) as error:
        parser.error(str(error))
    args.output.mkdir(parents=True, exist_ok=True)
    report_file = args.output / f"{args.target}-{args.arch}.json"
    report = {"schema_version": 1, "target": args.target, "arch": args.arch, "result": "fail",
              "format": "deb" if args.target.startswith("ubuntu-") else "rpm",
              "image": lock["targets"][args.target], "lock_sha256": sha256(args.lock),
              "kernel": platform.release(), "native": False}
    try:
        test(args, lock, report)
        report["result"] = "pass"
    except subprocess.CalledProcessError as error:
        report["reason"] = f"{error.cmd[0]} exited {error.returncode}"
        parser.exit(1, f"{report['reason']}\n")
    except (OSError, KeyError, TypeError, ValueError, AttributeError) as error:
        report["reason"] = str(error)
        parser.exit(1, f"{error}\n")
    finally:
        write_json(report_file, report)


if __name__ == "__main__":
    main()
