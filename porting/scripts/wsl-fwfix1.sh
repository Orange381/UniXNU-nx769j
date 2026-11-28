#!/usr/bin/env bash
set -u
P=/root/unixnu/uefi-sheng/Platforms/ZTE/nx769jPkg
echo "=== nx769j.fdf ==="
cat -n "$P/nx769j.fdf"
echo
echo "=== nx769j.dsc INF/Library classes ==="
grep -n "UniXNU\|DarwinBoot\|HobLib\|RAW" "$P/nx769j.dsc"