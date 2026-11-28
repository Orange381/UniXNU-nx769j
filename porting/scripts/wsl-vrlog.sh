#!/usr/bin/env bash
T=/root/unixnu/UniXNU/out/nx769j/ipados-17.7.11-21H461/nx769j
L=$T/logs/archive-10-build-verified-root.log
echo "== 编译命令 =="
grep -n "clang" $L | head -3
echo
echo "== 所有 error =="
grep -n "error:" $L | head
echo
echo "== 生成文件前 14 行 =="
sed -n '1,14p' $T/tree/build/verified-root/verified-root-policies.cpp