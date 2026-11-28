#!/usr/bin/env bash
B=/root/unixnu/UniXNU/out/nx769j/ipados-17.7.11-21H461/nx769j
echo "== 最近改动的日志 =="
find $B -name '*.log' -newermt '-15 minutes' -printf '%T@ %s %p\n' 2>/dev/null | sort -rn | head -10
echo
echo "== build/xnu 下的日志 =="
find $B/tree/build/xnu -maxdepth 2 -name '*.log' -printf '%s %p\n' 2>/dev/null | head -10
echo
echo "== 日志里带 error 的文件 =="
grep -rl -i "error:" $B/logs 2>/dev/null | head -10