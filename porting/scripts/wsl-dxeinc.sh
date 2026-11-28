#!/usr/bin/env bash
set -u
D=/root/unixnu/UniXNU-NX769J/firmware/Platforms/ZTE/nx769jPkg/Include/DXE.inc
echo "=== DXE.inc lines: $(wc -l < $D) ==="
head -40 "$D"
echo "..."
echo "=== names referenced in DXE.inc ==="
grep -oE "[A-Za-z0-9_]+\.efi" "$D" | sed "s/\.efi$//" | sort -u