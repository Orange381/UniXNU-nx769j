#!/usr/bin/env bash
T=/root/unixnu/UniXNU/out/nx769j/ipados-17.7.11-21H461/nx769j/tree
C=/root/unixnu/UniXNU/out/nx769j/ipados-17.7.11-21H461/nx769j/.config
echo "=== .config 里的 MOCKFS/PTHREAD/ARMCPU ==="
grep -n 'MOCKFS\|SOURCE_PTHREAD\|XNU_ARMCPU\|VERIFIED_ROOT\|BOOT_PROGRESS' "$C" | head -20
echo
echo "=== ipados.config ==="
cat /root/unixnu/UniXNU/profiles/os/ipados-17.7.11-21H461/configs/ipados.config
echo
echo "=== 脚本里 XNU_SOURCE_MOCKFS 的赋值点 ==="
grep -n 'XNU_SOURCE_MOCKFS' "$T/scripts/build-xnu-4k-baseline.sh"
echo
echo "=== kernel.py 传给 bash 的 env 键 ==="
grep -n "XNU_SOURCE" /root/unixnu/UniXNU/scripts/unixnu/kernel.py