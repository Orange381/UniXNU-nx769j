#!/usr/bin/env bash
W=/root/unixnu/UniXNU/out/nx769j/ipados-17.7.11-21H461/nx769j/tree/.cache/xnu-work
echo "== 谁 include <CoreEntitlements/...> =="
grep -rn "include <CoreEntitlements" $W --include=*.c --include=*.h --include=*.cpp | head
echo
echo "== necp_client 编译命令里的 -I（从 make 日志抓） =="
grep -n "necp_client.c" /root/unixnu/UniXNU/out/nx769j/ipados-17.7.11-21H461/nx769j/logs/kernel-bootstrap.log | head -3