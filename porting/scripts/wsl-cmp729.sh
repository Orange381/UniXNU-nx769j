#!/usr/bin/env bash
set -u
U=/root/unixnu/uefi-sheng
echo "=== nx729jPkg Include ==="
ls -l "$U/Platforms/ZTE/nx729jPkg/Include/" 2>/dev/null
echo "=== nx729j RAW.inc ==="
sed -n '1,40p' "$U/Platforms/ZTE/nx729jPkg/Include/RAW.inc" 2>/dev/null
echo "=== nx769j RAM.inc ==="
cat -n "$U/Platforms/ZTE/nx769jPkg/Include/RAM.inc"
echo "=== nx729j fdf includes ==="
grep -n "include Include" "$U/Platforms/ZTE/nx729jPkg/nx729j.fdf"
echo "=== HobLib/FdtLib in nx729j dsc ==="
grep -n "HobLib\|FdtLib" "$U/Platforms/ZTE/nx729jPkg/nx729j.dsc" | head