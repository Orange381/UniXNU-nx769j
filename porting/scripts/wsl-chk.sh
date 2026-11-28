#!/usr/bin/env bash
set -u
cd /root/unixnu/UniXNU-NX769J || exit 1
cat -n scripts/check-nx769j-firmware.py | sed -n '1,120p'