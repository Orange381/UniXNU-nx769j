#!/usr/bin/env bash
set -u
cd /root/unixnu/UniXNU || exit 1
grep -rn "init_data\|data_ramdisk\|OWNER_DATA_MOUNT" scripts/unixnu/*.py | head -25
echo "=== payload.py data section ==="
grep -n "data_ramdisk" -A6 -B2 scripts/unixnu/payload.py | head -60