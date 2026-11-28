#!/usr/bin/env python3
"""Publish serial-number as bytes, not as a string.

IOPlatformExpertDevice::configureDefaults() and publishPlatformUUIDAndSerial()
both do `OSData *mydata = (OSData *)getProperty("serial-number");` and then call
getBytesNoCopy(). A property published from a string-typed device tree entry is
an OSString, so that cast hands an OSString to OSData's virtual call: the kernel
takes a data abort during platform expert configuration, long before the console
exists, which is exactly the black screen with no panic text.

A real iPhone device tree stores serial-number as bytes (on D73AP it is a syscfg
reference); we have no syscfg, so the literal ASCII of the handset's own serial
goes in as a byte string.

Run from WSL:  python3 /mnt/d/9pios/porting/scripts/patch-adt-serial-bytes.py
"""
import difflib
import pathlib
import sys

BOARD = pathlib.Path("/root/unixnu/UniXNU-NX769J/board.toml")

SERIAL = "FY233031006F"
ORIGINAL = '''# The handset's own serial (Android ro.serialno / bootloader), not a donor value.
# D73AP's device tree only stores a syscfg reference here and this port has no
# syscfg, so publish the literal. IOPlatformExpert turns it into the readable
# serial-number property that Settings -> About displays.
serial-number = "FY233031006F"
'''

REPLACEMENT = '''# The handset's own serial (Android ro.serialno / bootloader), not a donor value.
# It must be BYTES: IOPlatformExpertDevice::configureDefaults() casts the
# property to OSData and calls getBytesNoCopy(), so a string-typed entry makes
# the kernel take a data abort before the console exists (black screen, no panic
# text). A real iPhone device tree also stores serial-number as bytes - on D73AP
# it is a syscfg reference, and this port has no syscfg.
[adt.root.bytes]
serial-number = "%s"
''' % SERIAL.encode("ascii").hex()


def main() -> int:
    text = BOARD.read_text(encoding="utf-8")
    if "[adt.root.bytes]" in text:
        print("serial already published as bytes")
        return 0
    if ORIGINAL not in text:
        print("pattern not found: string serial block", file=sys.stderr)
        return 1
    patched = text.replace(ORIGINAL, REPLACEMENT, 1)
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
