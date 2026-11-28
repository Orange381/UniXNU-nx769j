#!/usr/bin/env bash
set -u
cd /root/unixnu/UniXNU || exit 1
sed -n '200,275p' scripts/unixnu/payload.py
echo "=== devicetree.py 300-340 ==="
sed -n '300,340p' scripts/unixnu/devicetree.py