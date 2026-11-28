#!/usr/bin/env bash
set -u
cd /root/unixnu/UniXNU-NX769J || exit 1
python3 scripts/check-nx769j-firmware.py --uefi /root/unixnu/uefi-sheng 2>&1 | tail -30
echo "exit=$?"