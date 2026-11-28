#!/usr/bin/env bash
set -u
cd /root/unixnu/UniXNU || exit 1
echo "===== KERNEL ====="
./unixnu build kernel -D ../UniXNU-NX769J -j 8 2>&1 | tail -12
echo "===== PAYLOAD ====="
./unixnu build payload -D ../UniXNU-NX769J --uefi /root/unixnu/uefi-sheng -j 8 \
  --unique-chip-id 0xE90FC445 2>&1 | tail -20
echo "RC=$?"