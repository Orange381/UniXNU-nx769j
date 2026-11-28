#!/usr/bin/env bash
set -u
cd /root/unixnu/UniXNU || exit 1
./unixnu build payload -D ../UniXNU-NX769J --uefi /root/unixnu/uefi-sheng -j 8 \
  --unique-chip-id 0xE90FC445 2>&1 | tee /root/unixnu/payload.log | tail -45
echo "RC=${PIPESTATUS[0]}"