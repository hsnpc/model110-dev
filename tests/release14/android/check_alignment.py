"""Check MODEL 110 release .aab and universal .apk artifacts with Python 3.

Read all native libraries, including dependencies. AAB files also require
--bundletool to check the package request for generated APKs. No extraction,
signing, installation, or upload is performed.
"""
import argparse
from pathlib import Path
import struct
import subprocess
import sys
import zipfile

PAGE = 16384
# Android ABI name -> ELF class and machine number.
ABIS = {"arm64-v8a": (2, 183), "x86_64": (2, 62), "armeabi-v7a": (1, 40)}


def load_alignments(data, abi):
    """Return PT_LOAD alignment values. Enforce 16 KB pages for 64-bit ABIs."""
    elf_class, machine = ABIS[abi]
    if (data[:6] != b"\x7fELF" + bytes((elf_class, 1)) or
            struct.unpack_from("<HH", data, 16) != (3, machine)):
        raise ValueError("expected a little-endian shared object for " + abi)
    wide = elf_class == 2
    phoff, = struct.unpack_from("<Q" if wide else "<I", data, 32 if wide else 28)
    size, count = struct.unpack_from("<HH", data, 54 if wide else 42)
    fmt = struct.Struct("<IIQQQQQQ" if wide else "<IIIIIIII")
    if size != fmt.size or not phoff or phoff + size * count > len(data):
        raise ValueError("invalid program header table")
    loads = []
    for pos in range(phoff, phoff + count * size, size):
        fields = fmt.unpack_from(data, pos)
        if fields[0] != 1:  # PT_LOAD
            continue
        if wide:
            _, _, offset, vaddr, _, filesz, memsz, alignment = fields
        else:
            _, offset, vaddr, _, filesz, memsz, _, alignment = fields
        if filesz > memsz or offset + filesz > len(data):
            raise ValueError("invalid PT_LOAD bounds")
        if wide and (alignment < PAGE or alignment & (alignment - 1)
                     or (vaddr - offset) % alignment):
            raise ValueError(f"PT_LOAD offset {offset}, address {vaddr}, alignment {alignment}")
        loads.append(alignment)
    if not loads:
        raise ValueError("no PT_LOAD segments")
    return loads


def payload_offset(handle, entry):
    # The local and central directory can have different extra fields.
    handle.seek(entry.header_offset)
    magic, n, extra = struct.unpack("<4s22xHH", handle.read(30))
    if magic != b"PK\x03\x04":
        raise ValueError("invalid ZIP local header")
    return entry.header_offset + 30 + n + extra


def check(path, bundletool):
    bundle = path.suffix.lower() == ".aab"
    if not bundle and path.suffix.lower() != ".apk":
        raise ValueError("expected a .aab or universal .apk")
    names = set()
    with zipfile.ZipFile(path) as archive, path.open("rb") as raw:
        for entry in archive.infolist():
            fields = entry.filename.split("/")
            if not entry.filename.endswith(".so") or len(fields) < 3 or fields[-3] != "lib":
                continue
            abi, name = fields[-2:]
            if abi not in ABIS or (abi, name) in names:
                raise ValueError("unexpected ABI or duplicate library " + entry.filename)
            names.add((abi, name))
            try:
                align = load_alignments(archive.read(entry), abi)
                storage = "AAB storage"
                if not bundle:
                    storage = "compressed, extracted at install"
                    if entry.compress_type == zipfile.ZIP_STORED:
                        offset = payload_offset(raw, entry)
                        if offset % PAGE:
                            raise ValueError(f"unaligned APK data offset {offset}")
                        storage = f"APK data offset {offset}"
                print(f"{entry.filename}   ELF PT_LOAD {align}   {storage}")
            except (ValueError, struct.error) as exc:
                raise ValueError(entry.filename + " " + str(exc)) from exc
    missing = {(abi, lib) for abi in ABIS for lib in ("libtuner110.so", "libc++_shared.so")} - names
    if missing:
        raise ValueError("missing required libraries " + str(sorted(missing)))
    if bundle:
        if bundletool is None:
            raise ValueError("AAB alignment request unverified. Provide --bundletool PATH_TO_JAR")
        config = subprocess.check_output(
            ["java", "-jar", str(bundletool), "dump", "config", "--bundle=" + str(path)],
            text=True)
        if "PAGE_ALIGNMENT_16K" not in config or "PAGE_ALIGNMENT_4K" in config:
            raise ValueError("missing or conflicting 16 KB bundle alignment request")
        print("PAGE_ALIGNMENT_16K requested")
    print(f"PASS {path.name} ({len(names)} native libraries, 64-bit PT_LOAD checks)")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("files", type=Path, nargs="+")
    cli.add_argument("--bundletool", type=Path, help="local bundletool-all JAR for AAB config")
    args = cli.parse_args()
    passed = True
    for item in args.files:
        try:
            check(item, args.bundletool)
        except (OSError, ValueError, zipfile.BadZipFile, subprocess.CalledProcessError) as exc:
            print(f"FAIL {item.name} - {exc}", file=sys.stderr)
            passed = False
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
