#!/usr/bin/env bash
set -u
cd /root/unixnu/UniXNU-NX769J || exit 1
sed -n '120,240p' scripts/check-nx769j-firmware.py | cat -n