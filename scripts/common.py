"""Shared validation and file names for the build and release tools."""

import hashlib
import json
import re
import struct
from pathlib import Path

NAME = "ecr-credential-provider"
ARCH = {"amd64": ("x86_64", 62), "arm64": ("aarch64", 183)}
LICENSES = ("LICENSE", "NOTICE", "THIRD-PARTY-LICENSES", "BUNDLED-LICENSES")
TARGETS = ("ubuntu-22.04", "ubuntu-24.04", "ubuntu-26.04",
           "rocky-8", "rocky-9", "rocky-10")
REPOSITORY = "https://github.com/kubernetes/cloud-provider-aws.git"
SEMVER = r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)"
COMMIT = r"[0-9a-f]{40}"
HASH = r"[0-9a-f]{64}"
IMAGE = r"docker\.io/(?:library|rockylinux)/[a-z]+:[a-z0-9][a-z0-9.-]*@sha256:" + HASH


def require(condition, message):
    if not condition:
        raise ValueError(message)


def matches(value, pattern, name):
    require(isinstance(value, str) and re.fullmatch(pattern, value) is not None,
            f"invalid {name}")
    return value


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f"duplicate JSON key: {key}")
        result[key] = value
    return result


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_keys)


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def sha256(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def checked_file(path, expected):
    require(path.is_file() and not path.is_symlink(), f"missing regular file: {path}")
    require(sha256(path) == expected, f"SHA-256 mismatch: {path}")
    return path


def load_lock(path):
    lock = read_json(path)
    require(type(lock["schema_version"]) is int and lock["schema_version"] == 1,
            "unsupported lock schema")
    source = lock["upstream"]
    require(source["repository"] == REPOSITORY, "invalid upstream repository")
    matches(source["tag"], "v" + SEMVER, "upstream tag")
    for field in ("commit", "tag_object"):
        matches(source[field], COMMIT, f"upstream {field}")
    epoch = source["source_date_epoch"]
    require(type(epoch) is int and 0 < epoch <= 4294967295, "invalid source_date_epoch")
    package = lock["package"]
    revision = package["revision"]
    require(type(revision) is int and 0 < revision < 2147483647, "invalid package revision")
    matches(package["maintainer"], r"[A-Za-z0-9][A-Za-z0-9 .'-]* <[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}>",
            "package maintainer")
    toolchain = lock["toolchain"]
    matches(toolchain["go_version"], "go" + SEMVER, "Go patch version")
    image = matches(toolchain["image"], IMAGE, "Go image")
    require(image.startswith(f"docker.io/library/golang:{toolchain['go_version'][2:]}-"),
            "Go image tag must match the locked toolchain")
    require(set(lock["builders"]) == {"deb", "rpm"}, "invalid packager image set")
    require(set(lock["targets"]) == set(TARGETS), "invalid test image set")
    for field in ("builders", "targets"):
        for image in lock[field].values():
            matches(image, IMAGE, f"{field} image")
    sbom = lock["sbom"]
    matches(sbom["version"], SEMVER, "Syft version")
    require(set(sbom["archives"]) == set(ARCH), "invalid Syft architecture set")
    for digest in sbom["archives"].values():
        matches(digest, "sha256:" + HASH, "Syft archive digest")
    return lock


def package_info(lock):
    package = lock["package"]
    return {"name": NAME, "version": lock["upstream"]["tag"][1:],
            "revision": package["revision"], "maintainer": package["maintainer"]}


def platform(arch):
    return {"os": "linux", "goarch": arch, "deb_arch": arch, "rpm_arch": ARCH[arch][0]}


def toolchain_info(lock):
    image, digest = lock["toolchain"]["image"].split("@")
    return {"image": image, "image_digest": digest, "go_version": lock["toolchain"]["go_version"]}


def package_name(fmt, info, arch, revision=None):
    release = info["revision"] if revision is None else revision
    version = f"{info['version']}-{release}"
    if fmt == "deb":
        return f"{NAME}_{version}_{arch}.deb"
    require(fmt == "rpm", f"unknown package format: {fmt}")
    return f"{NAME}-{version}.{ARCH[arch][0]}.rpm"


def check_elf(path, arch):
    with path.open("rb") as binary:
        header = binary.read(64)
        require(len(header) == 64 and header[:7] == b"\x7fELF\x02\x01\x01",
                f"not a little-endian ELF64 executable: {path}")
        require(struct.unpack_from("<H", header, 18)[0] == ARCH[arch][1],
                f"unexpected ELF architecture: {path}")
        offset = struct.unpack_from("<Q", header, 32)[0]
        size, count = struct.unpack_from("<HH", header, 54)
        require(size == 56 and 0 < count < 1000, f"invalid ELF program table: {path}")
        binary.seek(offset)
        for _ in range(count):
            entry = binary.read(size)
            require(len(entry) == size and struct.unpack_from("<I", entry)[0] not in (2, 3),
                    f"invalid or dynamically linked binary: {path}")


def load_build(directory, lock_path):
    lock = load_lock(lock_path)
    manifest = read_json(directory / "build-manifest.json")
    require(manifest["schema_version"] == 1, "unsupported build manifest schema")
    require(manifest["lock"]["sha256"] == sha256(lock_path), "build lock has changed")
    require(manifest["upstream"] == lock["upstream"], "build source does not match the lock")
    require(manifest["package"] == package_info(lock), "build package metadata mismatch")
    require(manifest["toolchain"] == toolchain_info(lock), "build toolchain mismatch")
    matches(manifest["packaging"]["commit"], COMMIT, "packaging commit")
    arch = manifest["platform"]["goarch"]
    require(manifest["platform"] == platform(arch), "build architecture mismatch")
    binary = manifest["binary"]
    require(binary["filename"] == NAME, "unexpected binary name")
    path = checked_file(directory / NAME, binary["sha256"])
    require(path.stat().st_size == binary["size"], "binary size mismatch")
    check_elf(path, arch)
    require(set(manifest["licenses"]) == set(LICENSES), "invalid license file set")
    for name in LICENSES:
        checked_file(directory / "upstream-licenses" / name, manifest["licenses"][name])
    return manifest
