#!/usr/bin/env bash
set -u
U=/root/unixnu/uefi-sheng
echo "=== UniXNUPkg dirs ==="
find /root/unixnu -maxdepth 6 -type d -name "UniXNUPkg" 2>/dev/null
echo "=== RamDisk inf anywhere ==="
find /root/unixnu -name "UniXNURamDiskDxe.inf" 2>/dev/null
echo "=== nx769j.dsc 85,140 ==="
sed -n '85,140p' "$U/Platforms/ZTE/nx769jPkg/nx769j.dsc"