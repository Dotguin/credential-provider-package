#!/usr/bin/env python3
"""Generate an SPDX SBOM from an actual provider binary."""

import argparse
import os
import platform
import subprocess
import tarfile
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlretrieve

from common import NAME, checked_file, load_build, load_lock

parser = argparse.ArgumentParser(prog="generate-sbom.sh", description=__doc__)
parser.add_argument("--input", type=Path, required=True)
parser.add_argument("--output", type=Path, required=True)
args = parser.parse_args()
lock_path = args.input / "upstream.lock.json"

try:
    lock = load_lock(lock_path)
    manifest = load_build(args.input, lock_path)
    arch = manifest["platform"]["goarch"]
    native = {"x86_64": "amd64", "aarch64": "arm64"}[platform.machine()]
    version = lock["sbom"]["version"]
    filename = f"syft_{version}_linux_{native}.tar.gz"
    args.output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        archive = work / filename
        urlretrieve(f"https://github.com/anchore/syft/releases/download/v{version}/{filename}", archive)
        checked_file(archive, lock["sbom"]["archives"][native].removeprefix("sha256:"))
        syft = work / "syft"
        with tarfile.open(archive) as tar, syft.open("wb") as handle:
            member = tar.getmember("syft")
            if not member.isfile():
                raise ValueError("Syft archive lacks a regular executable")
            handle.write(tar.extractfile(member).read())
        syft.chmod(0o755)
        path = work / f"sbom-linux-{arch}.spdx.json"
        env = {**os.environ, "SYFT_CHECK_FOR_APP_UPDATE": "false"}
        binary = (args.input / NAME).resolve()
        subprocess.run([str(syft), "scan", f"file:{binary}", "-o", f"spdx-json={path}"],
                       cwd=work, env=env, check=True)
        destination = args.output / path.name
        with destination.open("xb") as target:
            target.write(path.read_bytes())
except (OSError, KeyError, TypeError, ValueError, AttributeError, subprocess.CalledProcessError) as error:
    parser.exit(1, f"{error}\n")
