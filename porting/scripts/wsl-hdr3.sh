#!/usr/bin/env bash
W=/root/unixnu/UniXNU/out/nx769j/ipados-17.7.11-21H461/nx769j/tree/.cache/xnu-work
B=$W/scripts/build-xnu-4k-baseline.sh
echo "== 脚本里 EXTERNAL_HEADERS / SDK include 相关 =="
grep -n "EXTERNAL_HEADERS\|usr/include\|HeaderMap\|header_map" "$B" | head -20
echo
echo "== EXTERNAL_HEADERS 顶层目录 =="
ls $W/EXTERNAL_HEADERS | head -30
echo
echo "== CoreEntitlements 内容 =="
ls $W/EXTERNAL_HEADERS/CoreEntitlements