"""Regression tests for lock and binary integrity checks."""

import copy
import json
import struct
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from common import check_elf, load_lock, package_info, package_name


class InputsTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.directory = Path(temp.name)
        self.lock = load_lock(ROOT / "upstream.lock.json")

    def check_modified_lock(self, group, field, value):
        data = copy.deepcopy(self.lock)
        data[group][field] = value
        filename = self.directory / "lock.json"
        filename.write_text(json.dumps(data))
        with self.assertRaises(ValueError):
            load_lock(filename)

    def test_reject_invalid_lock_values(self):
        for group, field, value in (
            ("upstream", "tag", "v01.37.0"),
            ("upstream", "tag", "v1.37.0-rc.1"),
            ("upstream", "repository", "https://github.com/other/upstream.git"),
            ("upstream", "tag_object", "latest"),
            ("package", "revision", True),
            ("package", "revision", 0),
            ("package", "maintainer", "Example\nDepends: other"),
            ("toolchain", "image", "docker.io/library/golang:latest"),
        ):
            with self.subTest(group=group, field=field, value=value):
                self.check_modified_lock(group, field, value)

    def test_duplicate_keys_are_rejected(self):
        filename = self.directory / "lock.json"
        filename.write_text('{"schema_version": 2, "schema_version": 1}')
        with self.assertRaisesRegex(ValueError, "duplicate JSON key"):
            load_lock(filename)

    def test_filenames_follow_locked_version_and_architecture(self):
        info = package_info(self.lock)
        version, revision = info["version"], info["revision"]
        self.assertEqual(package_name("rpm", info, "arm64"),
                         f"ecr-credential-provider-{version}-{revision}.aarch64.rpm")
        self.assertEqual(package_name("deb", info, "amd64", revision + 1),
                         f"ecr-credential-provider_{version}-{revision + 1}_amd64.deb")

    def test_elf_requires_correct_machine_and_no_interpreter(self):
        executable = self.directory / "binary"
        fixture = bytearray(120)
        fixture[:7] = b"\x7fELF\x02\x01\x01"
        struct.pack_into("<H", fixture, 18, 62)
        struct.pack_into("<Q", fixture, 32, 64)
        struct.pack_into("<HH", fixture, 54, 56, 1)
        struct.pack_into("<I", fixture, 64, 1)
        executable.write_bytes(fixture)
        check_elf(executable, "amd64")
        with self.assertRaisesRegex(ValueError, "unexpected ELF architecture"):
            check_elf(executable, "arm64")
        struct.pack_into("<I", fixture, 64, 3)
        executable.write_bytes(fixture)
        with self.assertRaisesRegex(ValueError, "dynamically linked"):
            check_elf(executable, "amd64")


if __name__ == "__main__":
    unittest.main()
