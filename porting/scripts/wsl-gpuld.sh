#!/usr/bin/env bash
C=/root/unixnu/UniXNU/out/nx769j/ipados-17.7.11-21H461/nx769j/.config
grep -n 'EXTRA_LD_ARCHIVES\|nx769j-gpu' "$C"
echo "=== defconfig 里 ==="
grep -n 'EXTRA_LD_ARCHIVES\|nx769j-gpu' /root/unixnu/UniXNU-NX769J/configs/nx769j_defconfig