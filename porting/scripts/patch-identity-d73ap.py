#!/usr/bin/env python3
"""Forge the iPhone 14 Pro (iPhone15,2 / D73AP) ADT identity in board.toml.

Every value below is copied from Apple's own device tree for iPhone15,2, pulled
out of the iOS 16.5 (20F66) IPSW by porting/scripts/fetch-d73ap-dt.py and
porting/scripts/extract-edt-keys.py:

  Firmware/all_flash/DeviceTree.d73ap.im4p  48,294 bytes
  sha256 080e49dfd4f9b83efe329cf359322e9d52098eb73753b757ef8036998c4db243

The iOS 16.5 OS profile forges iPhone X (iPhone10,3 / D22AP). A top-level [adt]
table in board.toml is merged over the profile's, so this only changes values.
"""
import os
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(os.environ.get('NX_DEVICE') or '/root/unixnu/UniXNU-NX769J')
BOARD = ROOT / 'board.toml'
MARK = '# --- iPhone 14 Pro identity (D73AP) ---'
BLOCK = f"""{MARK}
# Values read out of Firmware/all_flash/DeviceTree.d73ap.im4p of the iPhone15,2
# iOS 16.5 (20F66) restore image (48,294 bytes, sha256 080e49dfd4f9b83e...).
# Apple's root compatible there is "D73AP", "iPhone15,2", "AppleARM"; XNU reads
# the first entry as the hardware model, so only that one is prepended.
[adt.root.string]
model = "iPhone15,2"
target-type = "D73"
target-sub-type = "D73AP"
compatible = "D73AP"

[adt.product.string]
product-name = "iPhone 14 Pro"
product-description = "iPhone 14 Pro"
artwork-device-idiom = "phone"
artwork-display-gamut = "P3"
wifi-chipset = "4387"
baseband-chipset = "mav22"
graphics-featureset-class = "APPLE8"
graphics-featureset-fallbacks = "APPLE7:APPLE6:APPLE5:APPLE4:APPLE3:APPLE3v1:APPLE2:APPLE1:GLES2,0"

[adt.product.u32]
artwork-device-subtype = 2556
artwork-scale-factor = 3

"""


def main():
    text = BOARD.read_text(encoding='utf-8')
    if MARK in text:
        print('board.toml already carries the D73AP identity; nothing to do')
        return
    anchor = '[payload.adt]'
    if anchor not in text:
        sys.exit('board.toml has no [payload.adt] section to insert before')
    updated = text.replace(anchor, BLOCK + anchor, 1)
    BOARD.write_text(updated, encoding='utf-8')
    print(subprocess.run(['git', 'diff', '--', 'board.toml'], cwd=ROOT, text=True,
                         capture_output=True).stdout)


if __name__ == '__main__':
    main()
