#!/usr/bin/env bash
set -u
cd /root/unixnu/UniXNU-NX769J || exit 1
cp scripts/check-nx769j-firmware.py /tmp/chk.before
python3 /mnt/d/9pios/porting/scripts/patch_firmware_preflight2.py
echo "=== diff ==="
diff -u /tmp/chk.before scripts/check-nx769j-firmware.py | head -60
echo "=== preflight ==="
python3 scripts/check-nx769j-firmware.py --uefi /root/unixnu/uefi-sheng 2>&1 | tail -20