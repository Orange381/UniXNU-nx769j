#!/usr/bin/env bash
set -u
cd /root/unixnu/UniXNU || exit 1
O=out/nx769j/ipados-17.7.11-21H461/nx769j
./unixnu bootimg -D ../UniXNU-NX769J --uefi /root/unixnu/uefi-sheng --dtb "$O/device-tree/hardware.dtb" 2>&1 | tail -25
echo "RC=$?"
ls -l "$O/boot.img" 2>/dev/null