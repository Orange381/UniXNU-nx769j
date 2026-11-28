#!/usr/bin/env bash
set -u
cd /root/unixnu/UniXNU-NX769J || exit 1
python3 /mnt/d/9pios/porting/scripts/patch_firmware_preflight.py
echo "=== syntax check ==="
python3 -c "import ast,sys; ast.parse(open('scripts/check-nx769j-firmware.py').read()); print('checker parses ok')"