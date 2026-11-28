#!/usr/bin/env bash
set -u
echo "=== edk2 build procs ==="
ps -eo pid,etime,pcpu,comm,args --sort=-pcpu | grep -E "build|clang|ld.lld|GenFw" | grep -v grep | head -12
echo "=== build dir ==="
ls -l /root/unixnu/uefi-sheng/Build/nx769jPkg 2>/dev/null | head
echo "=== newest files ==="
find /root/unixnu/uefi-sheng/Build -newermt "-6 minutes" -type f 2>/dev/null | head -10
echo "=== log size ==="
stat -c "%s %y" /root/unixnu/fwbuild.log