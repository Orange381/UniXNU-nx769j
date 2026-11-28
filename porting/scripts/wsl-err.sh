#!/usr/bin/env bash
T=/root/unixnu/UniXNU/out/nx769j/ipados-17.7.11-21H461/nx769j
L=$T/logs/kernel-bootstrap.log
echo "== error: 行 =="
grep -n "error:" $L | head -15
echo
echo "== 第一个 error 的上下文 =="
N=$(grep -n "error:" $L | head -1 | cut -d: -f1)
sed -n "$((N-6)),$((N+12))p" $L