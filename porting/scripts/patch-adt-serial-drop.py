#!/usr/bin/env python3
"""Drop serial-number from the ADT.

IODTPlatformExpert::createSystemSerialNumberString() (iokit/Kernel/
IOPlatformExpert.cpp:2026) does not copy a plain C string: for a serial without
a hyphen it executes

    memcpy(SerialNo, serialNumber + 13, 8);
    memcpy(&SerialNo[8], serialNumber, 3);

so the property must be a 21-byte Apple serial blob. Our 12-byte ASCII serial
made it read past the end of the OSData during platform expert configuration -
a data abort long before the console exists, i.e. black screen with no panic
text. The readable serial is a nicety; About already works from product-id, so
the property goes away entirely until we can encode a real 21-byte blob.

Run from WSL:  python3 /mnt/d/9pios/porting/scripts/patch-adt-serial-drop.py
"""
import difflib
import pathlib
import sys

BOARD = pathlib.Path("/root/unixnu/UniXNU-NX769J/board.toml")

BLOCK = '''# The handset's own serial (Android ro.serialno / bootloader), not a donor value.
# It must be BYTES: IOPlatformExpertDevice::configureDefaults() casts the
# property to OSData and calls getBytesNoCopy(), so a string-typed entry makes
# the kernel take a data abort before the console exists (black screen, no panic
# text). A real iPhone device tree also stores serial-number as bytes - on D73AP
# it is a syscfg reference, and this port has no syscfg.
[adt.root.bytes]
serial-number = "465932333330333130303646"

'''


def main() -> int:
    text = BOARD.read_text(encoding="utf-8")
    if "serial-number" not in text:
        print("no serial-number in board.toml")
        return 0
    if BLOCK not in text:
        print("pattern not found: serial bytes block", file=sys.stderr)
        return 1
    patched = text.replace(BLOCK, "", 1)
    BOARD.write_text(patched, encoding="utf-8")
    diff = difflib.unified_diff(
        text.splitlines(keepends=True),
        patched.splitlines(keepends=True),
        fromfile="a/board.toml",
        tofile="b/board.toml",
        n=5,
    )
    sys.stdout.write("".join(diff))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
