#!/usr/bin/env bash
set -u
U=/root/unixnu/uefi-sheng
echo "=== UniXNURamDiskDxe.inf ==="
find "$U" -path "*UniXNURamDiskDxe*" -name "*.inf" | head -3 | while read f; do echo "--- $f"; cat "$f"; done
echo "=== dsc LibraryClasses tail ==="
grep -n "LibraryClasses" "$U/Platforms/ZTE/nx769jPkg/nx769j.dsc"