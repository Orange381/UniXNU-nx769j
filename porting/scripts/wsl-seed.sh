#!/usr/bin/env bash
set -u
cd /root/unixnu/UniXNU-NX769J || exit 1
ls -l scripts/ | grep -i "seed\|policy\|root" 
echo "=== build-data-seed usage ==="
sed -n '1,40p' scripts/build-data-seed.py 2>/dev/null