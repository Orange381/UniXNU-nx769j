#!/usr/bin/env bash
set -u
cd /root/unixnu/UniXNU-NX769J || exit 1
echo "=== ipados.config ==="
cat os-profiles/../firmware 2>/dev/null >/dev/null
cat /root/unixnu/UniXNU/profiles/os/ipados-17.7.11-21H461/configs/ipados.config
echo "=== defconfig OWNER/DATA ==="
grep -n "OWNER\|DATA" configs/nx769j_defconfig
echo "=== resolved .config OWNER/DATA ==="
grep -n "OWNER\|CONFIG_XNU_DATA" /root/unixnu/UniXNU/out/nx769j/ipados-17.7.11-21H461/nx769j/.config
echo "=== payload.runtime spec? ==="
grep -n "\[payload" -A2 board.toml | head -20