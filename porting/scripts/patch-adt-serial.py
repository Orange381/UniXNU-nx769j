#!/usr/bin/env python3
"""Publish the device serial number in the ADT.

IOPlatformExpert parses "serial-number" from the platform node and publishes the
readable form (iokit/Kernel/IOPlatformExpert.cpp:1456 and :2180). Neither the
iOS 16.5 profile nor our board.toml supplied one, so userland had no serial at
all - a plausible reason the Settings -> General -> About sheet cannot render.

The value is the real serial of this handset, read from Android on the live
device (/sys/devices/soc0/serial_number is numeric; the alphanumeric serial
comes from the bootloader's ro.serialno), record section 1.15. The D73AP device
tree only carries a syscfg reference for it, and this port has no syscfg, so a
literal is the only option - it is NOT copied from a donor iPhone.

Run from WSL:  python3 /mnt/d/9pios/porting/scripts/patch-adt-serial.py
"""
import difflib
import pathlib
import sys

BOARD = pathlib.Path("/root/unixnu/UniXNU-NX769J/board.toml")

ANCHOR = 'compatible = "D73AP"\n'
ADDED = '''compatible = "D73AP"
# The handset's own serial (Android ro.serialno / bootloader), not a donor value.
# D73AP's device tree only stores a syscfg reference here and this port has no
# syscfg, so publish the literal. IOPlatformExpert turns it into the readable
# serial-number property that Settings -> About displays.
serial-number = "FY233031006F"
'''


def main() -> int:
    text = BOARD.read_text(encoding="utf-8")
    if 'serial-number = "FY233031006F"' in text:
        print("serial-number already present")
        return 0
    if ANCHOR not in text:
        print("pattern not found: [adt.root.string] compatible", file=sys.stderr)
        return 1
    patched = text.replace(ANCHOR, ADDED, 1)
    BOARD.write_text(patched, encoding="utf-8")
    diff = difflib.unified_diff(
        text.splitlines(keepends=True),
        patched.splitlines(keepends=True),
        fromfile="a/board.toml",
        tofile="b/board.toml",
        n=6,
    )
    sys.stdout.write("".join(diff))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
