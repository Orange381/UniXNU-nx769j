#!/usr/bin/env bash
set -u
cd /root/unixnu || exit 1
mkdir -p uefi-sheng/Binaries
cp -a /root/unixnu/uefi-nx769j/Binaries/nx769j uefi-sheng/Binaries/ 2>/dev/null
find uefi-sheng/Binaries -type f | head
echo "=== build firmware ==="
cd /root/unixnu/UniXNU || exit 1
timeout 1200 ./unixnu build firmware -D ../UniXNU-NX769J --uefi /root/unixnu/uefi-sheng -j 8 2>&1 | tail -30