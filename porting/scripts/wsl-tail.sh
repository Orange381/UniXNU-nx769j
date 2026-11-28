#!/usr/bin/env bash
set -u
echo "=== log size ==="
ls -l /root/unixnu/fwbuild.log 2>/dev/null
echo "=== tail 25 ==="
tail -25 /root/unixnu/fwbuild.log 2>/dev/null
echo "=== errors so far ==="
grep -n -i "error\|failed" /root/unixnu/fwbuild.log 2>/dev/null | tail -10
echo "=== fd? ==="
find /root/unixnu/uefi-sheng/Build -name "SILICIUM_UEFI.fd" 2>/dev/null