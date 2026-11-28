#!/usr/bin/env bash
set -u
cd /root/unixnu/UniXNU || exit 1
./unixnu bootimg -D ../UniXNU-NX769J --uefi /root/unixnu/uefi-sheng 2>&1 | tail -25
echo "RC=$?"
ls -l out/nx769j/ipados-17.7.11-21H461/nx769j/boot.img 2>/dev/null