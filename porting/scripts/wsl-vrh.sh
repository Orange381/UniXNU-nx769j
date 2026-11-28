#!/usr/bin/env bash
T=/root/unixnu/UniXNU/out/nx769j/ipados-17.7.11-21H461/nx769j/tree
H=$(find $T -name VerifiedBlockPolicy.h | head -3)
echo "HEADERS: $H"
for f in $H; do echo "--- $f"; grep -n "NativeVerifiedBlockPolicy" "$f"; done
echo
echo "== 生成器里写这两行的位置 =="
grep -n "NativeVerifiedBlockPolicy\|verified_root_policies\[" $T/scripts/build-verified-root.py