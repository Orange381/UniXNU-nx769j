#!/usr/bin/env bash
set -u
cd /root/unixnu/UniXNU-NX769J || exit 1
echo "=== extract DXE layout ==="
python3 scripts/extract-uefi-drivers.py --image /root/unixnu/work/uefi.img \
  --out /root/unixnu/work/uefi-efi \
  --layout /root/unixnu/uefi-nx769j 2>&1 | tail -25
echo
echo "=== layout tree ==="
find /root/unixnu/uefi-nx769j -type f | head -20
find /root/unixnu/uefi-nx769j -type f | wc -l
echo
echo "=== extract firmware DTB (tree 2) ==="
python3 scripts/extract-firmware-dtb.py --vendor-boot /root/unixnu/work/vendor_boot.img \
  -o /root/unixnu/work/nx769j.dtb --dts /root/unixnu/work/nx769j.dts --tree 2 2>&1 | tail -30