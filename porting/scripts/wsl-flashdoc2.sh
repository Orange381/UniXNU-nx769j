#!/usr/bin/env bash
set -u
cd /root/unixnu/UniXNU-NX769J || exit 1
sed -n '80,200p' docs/FLASHING.md
echo "=== grep boot commands in docs ==="
grep -rn "fastboot boot\|fastboot flash\|unknown command" docs/ README.md | head -20