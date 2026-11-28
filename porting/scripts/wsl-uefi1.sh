#!/usr/bin/env bash
cd /root/unixnu/UniXNU || exit 1
./unixnu --help 2>&1 | head -40
echo "=== clone uefi-sheng ==="
cd /root/unixnu || exit 1
if [ -d uefi-sheng ]; then echo "exists"; else
  git clone --depth 1 https://ghfast.top/https://github.com/UniXNU/uefi-sheng.git uefi-sheng 2>&1 | tail -5
fi
du -sh uefi-sheng 2>/dev/null
ls uefi-sheng 2>/dev/null | head -20