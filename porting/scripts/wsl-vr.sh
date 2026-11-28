#!/usr/bin/env bash
T=/root/unixnu/UniXNU/out/nx769j/ipados-17.7.11-21H461/nx769j/tree
echo "== 生成的 cpp =="
cat $T/build/verified-root/verified-root-policies.cpp
echo
echo "== 类型定义在哪 =="
grep -rn "NativeVerifiedBlockPolicy" $T/drivers/VerifiedRoot 2>/dev/null | head