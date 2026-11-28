#!/usr/bin/env bash
set -u
cd /root/unixnu/UniXNU || exit 1
echo "=== prepare-offline-data.py (1,25) ==="
sed -n '1,25p' scripts/prepare-offline-data.py
echo "=== linux apfs tooling mentions ==="
grep -rn "mkfs.apfs\|apfs-fuse\|newfs_apfs" scripts/ docs/ 2>/dev/null | head -5
echo "=== workflows ==="
ls .github/workflows/ 2>/dev/null