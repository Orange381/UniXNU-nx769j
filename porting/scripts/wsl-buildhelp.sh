#!/usr/bin/env bash
cd /root/unixnu/UniXNU || exit 1
./unixnu build --help 2>&1 | head -40
echo "=== which Binaries does board expect ==="
grep -n "Binaries\|uefi" /root/unixnu/UniXNU-NX769J/board.toml | head -20