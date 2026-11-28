#!/usr/bin/env bash
set -u
f=/root/unixnu/UniXNU/scripts/unixnu/firmware.py
grep -n "shutil\|copy\|symlink\|Platforms/\|Binaries\|Configs" "$f" | head -40
echo "=== lines 1-40 ==="
sed -n '1,40p' "$f"