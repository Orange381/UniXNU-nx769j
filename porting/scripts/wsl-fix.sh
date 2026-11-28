#!/usr/bin/env bash
set -u
cd /root/unixnu/UniXNU || exit 1
echo "=== prepare-owner-data-fixture.py (1,45) ==="
sed -n '1,45p' scripts/prepare-owner-data-fixture.py
echo "=== make-data-seed.py (1,30) ==="
sed -n '1,30p' scripts/make-data-seed.py