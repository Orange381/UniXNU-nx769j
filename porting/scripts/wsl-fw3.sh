#!/usr/bin/env bash
set -u
echo "=== device firmware dir ==="
find /root/unixnu/UniXNU-NX769J/firmware -maxdepth 3 -type d | head -20
find /root/unixnu/UniXNU-NX769J/firmware -maxdepth 3 -type f | head -20
echo "=== uefi Resources/Configs ==="
ls /root/unixnu/uefi-sheng/Resources/Configs/ | head -20
echo "=== sample ZTE config ==="
ls /root/unixnu/uefi-sheng/Resources/Configs/ | grep -i zte | head