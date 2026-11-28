#!/usr/bin/env bash
set -u
U=/root/unixnu/uefi-sheng
echo "=== Common.fdf.inc locations ==="
find "$U" -name "Common.fdf.inc" -not -path "*/Build/*" 2>/dev/null | head
echo "=== include lines in nx769j.fdf ==="
grep -n "!include" "$U/Platforms/ZTE/nx769jPkg/nx769j.fdf"