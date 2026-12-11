#!/usr/bin/env bash
set -u
cd /root/unixnu/UniXNU || exit 1
sed -n '40,140p' scripts/unixnu/runtime.py | cat -n