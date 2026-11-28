#!/usr/bin/env bash
set -u
U=/root/unixnu/uefi-sheng
echo "=== extracted layout dirs ==="
ls -d /root/unixnu/uefi-nx769j 2>/dev/null && find /root/unixnu/uefi-nx769j -maxdepth 3 -type d | head -20
echo "=== any RawFiles / Panel on disk ==="
find /root/unixnu -maxdepth 5 -iname "RawFiles" -o -maxdepth 5 -iname "Panel_*.xml" 2>/dev/null | head -20
echo "=== Binaries/nx769j tree ==="
find "$U/Binaries/nx769j" -maxdepth 4 | head -30
echo "=== nx769j fdf 70-100 ==="
sed -n '70,100p' "$U/Platforms/ZTE/nx769jPkg/nx769j.fdf"