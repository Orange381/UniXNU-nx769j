#!/usr/bin/env bash
cd /root/unixnu/UniXNU || exit 1
echo "=== feeds for uefi ==="
grep -n "uefi" /root/unixnu/UniXNU-NX769J/feeds.toml | head -20
echo "=== lock uefi ==="
grep -n "uefi" /root/unixnu/UniXNU-NX769J/unixnu.lock | head -10
echo "=== try firmware build ==="
timeout 900 ./unixnu build firmware -D ../UniXNU-NX769J -j 8 2>&1 | tail -40