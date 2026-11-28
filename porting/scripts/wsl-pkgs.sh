#!/usr/bin/env bash
cd /root/unixnu/UniXNU || exit 1
echo "== setup-toolchain.py --print-packages =="
python3 scripts/linux/setup-toolchain.py --print-packages 2>&1 | head -60
echo
echo "== script size / help =="
wc -l scripts/linux/setup-toolchain.py
python3 scripts/linux/setup-toolchain.py --help 2>&1 | head -30