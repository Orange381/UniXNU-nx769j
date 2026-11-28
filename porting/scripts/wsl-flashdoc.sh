#!/usr/bin/env bash
set -u
cd /root/unixnu/UniXNU-NX769J || exit 1
echo "=== docs/FLASHING.md ==="
sed -n '1,80p' docs/FLASHING.md
echo
echo "=== board.toml [bootimg] ==="
grep -n -A 25 "^\[bootimg" board.toml | head -60