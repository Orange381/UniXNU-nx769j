#!/usr/bin/env bash
T=/root/unixnu/UniXNU/out/nx769j/ipados-17.7.11-21H461/nx769j
F=$T/tree/.cache/xnu-work/bsd/kern/kern_memorystatus_freeze.c
echo "== 相关行 125-145 =="
sed -n '125,145p' $F | cat -n | sed 's/^/  /'
echo
echo "== 谁改过这个文件 =="
grep -l "kern_memorystatus_freeze" $T/patches/xnu/*.patch | head
echo
echo "== 日志里该文件的完整报错块 =="
L=$T/logs/kernel-bootstrap.log
N=$(grep -n "kern_memorystatus_freeze.c:136" $L | head -1 | cut -d: -f1)
sed -n "$((N-2)),$((N+10))p" $L