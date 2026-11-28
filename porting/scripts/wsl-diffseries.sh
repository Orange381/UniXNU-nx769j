#!/usr/bin/env bash
U=/root/unixnu/UniXNU
D=/root/unixnu/UniXNU-NX769J
echo "=== device series ($(grep -cve '^\s*$' -e '^#' "$D/patches/xnu/series") 行) ==="
cat "$D/patches/xnu/series"