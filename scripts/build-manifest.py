#!/usr/bin/env python3
"""Record build inputs and independently verify the exported binary."""

import json
import sys
from pathlib import Path

from common import (LICENSES, NAME, check_elf, load_lock, package_info, platform,
                    require, sha256, toolchain_info, write_json)

directory = Path(sys.argv[1])
arch, commit, dirty = sys.argv[2:]
lock_path = directory / "upstream.lock.json"
lock = load_lock(lock_path)
binary = directory / NAME
check_elf(binary, arch)

native = (directory / "native-arch").read_text().strip()
smoke = (directory / "smoke-status").read_text().strip()
unit_log = directory / "upstream-unit.jsonl"
unit_results = [json.loads(line) for line in unit_log.read_text().splitlines()]
require(any(result.get("Action") == "pass" and not result.get("Test")
            and result.get("Package", "").endswith("/cmd/ecr-credential-provider")
            for result in unit_results), "missing upstream package test success")
require(smoke == ("pass" if arch == native else "not-run"), "unexpected smoke status")

tag = lock["upstream"]["tag"]
manifest = {
    "schema_version": 1,
    "upstream": lock["upstream"],
    "package": package_info(lock),
    "platform": platform(arch),
    "toolchain": toolchain_info(lock),
    "build": {
        "env": {"CGO_ENABLED": "0", "GOOS": "linux", "GOARCH": arch,
                "GOAMD64": "v1", "GOARM64": "v8.0", "GOTOOLCHAIN": "local", "GOWORK": "off"},
        "flags": ["-mod=readonly", "-trimpath", "-buildvcs=false",
                  f"-ldflags=-s -w -X main.gitVersion={tag}"],
        "go_build_info_sha256": sha256(directory / "go-build-info.txt"),
    },
    "binary": {"filename": NAME, "sha256": sha256(binary), "size": binary.stat().st_size},
    "licenses": {name: sha256(directory / "upstream-licenses" / name) for name in LICENSES},
    "packaging": {"commit": commit, "dirty": dirty == "true"},
    "lock": {"sha256": sha256(lock_path)},
    "tests": {"arch": native, "upstream_unit": "pass", "upstream_unit_sha256": sha256(unit_log),
              "binary_smoke": smoke},
}
write_json(directory / "build-manifest.json", manifest)
