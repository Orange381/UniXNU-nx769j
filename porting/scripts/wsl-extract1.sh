#!/usr/bin/env bash
set -u
mkdir -p /root/unixnu/work
cp -f /mnt/d/9pios/porting/dumps/raw/r1/uefi_a.img /root/unixnu/work/uefi.img
cp -f /mnt/d/9pios/porting/dumps/raw/r1/vendor_boot_a.img /root/unixnu/work/vendor_boot.img
cd /root/unixnu/UniXNU-NX769J || exit 1
echo "=== list DXE ==="
python3 scripts/extract-uefi-drivers.py --image /root/unixnu/work/uefi.img 2>&1 | head -70