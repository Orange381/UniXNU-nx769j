#!/usr/bin/env bash
set -u
cd /root/unixnu/UniXNU || exit 1
echo "=== grep chip_id in scripts/unixnu ==="
grep -rn "chip_id" scripts/unixnu/*.py | head -30
echo
echo "=== payload adt keys ==="
grep -rn "ipad_identity\|owned_memory_size\|unique_chip_id" scripts/unixnu/*.py | head -20