#!/usr/bin/env bash
cd /root/unixnu/UniXNU-NX769J || exit 1
ls scripts/ | head -60
echo "=== extract-uefi-drivers help ==="
python3 scripts/extract-uefi-drivers.py --help 2>&1 | head -30
echo "=== extract-firmware-dtb help ==="
python3 scripts/extract-firmware-dtb.py --help 2>&1 | head -30