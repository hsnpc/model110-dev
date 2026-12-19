"""Synthetic library and package fixtures for check_alignment.py."""
import contextlib
import io
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from check_alignment import ABIS, PAGE, check, load_alignments


def fixture(abi, alignment=PAGE):
    kind, machine = ABIS[abi]
    b = bytearray(512)
    b[:6] = b"\x7fELF" + bytes((kind, 1))
    struct.pack_into("<HH", b, 16, 3, machine)
    if kind == 2:
        struct.pack_into("<Q", b, 32, 64)
        struct.pack_into("<HH", b, 54, 56, 2)
        struct.pack_into("<IIQQQQQQ", b, 64, 1, 4, 0, 0, 0, 160, 180, PAGE)
        struct.pack_into("<IIQQQQQQ", b, 120, 1, 5, 256, PAGE+256, 0, 16, 32, alignment)
    else:
        struct.pack_into("<I", b, 28, 52)
        struct.pack_into("<HH", b, 42, 32, 1)
        struct.pack_into("<IIIIIIII", b, 52, 1, 0, 0, 0, 120, 240, 4, alignment)
    return bytes(b)


def package(path, bad=""):
    with zipfile.ZipFile(path, "w") as z:
        for abi in ABIS:
            for lib in ("libtuner110.so", "liboboe.so", "libc++_shared.so"):
                if lib == "libc++_shared.so" and bad == "missing":
                    continue
                prefix = "base/" if path.suffix == ".aab" else ""
                name = f"{prefix}lib/{abi}/{lib}"
                member = zipfile.ZipInfo(name)
                if not prefix and bad != "zip":
                    # Add a valid private field to pad each local data offset.
                    size = (-(z.fp.tell() + 30 + len(name) + 4)) % PAGE
                    member.extra = struct.pack("<HH", 0x9431, size) + bytes(size)
                small = abi == "armeabi-v7a" or (lib == "liboboe.so" and bad == "elf")
                z.writestr(member, fixture(abi, 4096 if small else PAGE))


class CheckTests(unittest.TestCase):
    def test_elf(self):
        for abi in ABIS:
            self.assertEqual(load_alignments(fixture(abi), abi)[-1], PAGE)
        with self.assertRaises(ValueError):
            load_alignments(fixture("x86_64"), "arm64-v8a")
        with self.assertRaises(ValueError):
            load_alignments(fixture("x86_64")[:160], "x86_64")

    def test_apk(self):
        with tempfile.TemporaryDirectory() as temp, contextlib.redirect_stdout(io.StringIO()):
            path = Path(temp) / "universal.apk"
            package(path)
            check(path, None)
            for kind, reason in (("elf", "liboboe.so"), ("zip", "offset"), ("missing", "required")):
                package(path, bad=kind)
                with self.assertRaisesRegex(ValueError, reason):
                    check(path, None)

    @patch("check_alignment.subprocess.check_output")
    def test_aab(self, dump):
        with tempfile.TemporaryDirectory() as temp, contextlib.redirect_stdout(io.StringIO()):
            path = Path(temp) / "release.aab"
            package(path)
            with self.assertRaisesRegex(ValueError, "unverified"):
                check(path, None)
            for value in ("PAGE_ALIGNMENT_4K", "", "PAGE_ALIGNMENT_4K PAGE_ALIGNMENT_16K"):
                dump.return_value = value
                with self.assertRaisesRegex(ValueError, "request"):
                    check(path, "bundletool.jar")
            dump.return_value = "PAGE_ALIGNMENT_16K"
            check(path, "bundletool.jar")


if __name__ == "__main__":
    unittest.main()
