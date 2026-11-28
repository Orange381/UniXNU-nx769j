#!/usr/bin/env bash
set -u
cd /root/unixnu/UniXNU || exit 1
grep -rn "Resources/Configs" scripts/unixnu/*.py | head -20
echo "=== firmware.py head ==="
sed -n '1,80p' scripts/unixnu/firmware.py