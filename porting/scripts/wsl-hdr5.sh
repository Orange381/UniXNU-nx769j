#!/usr/bin/env bash
W=/root/unixnu/UniXNU/out/nx769j/ipados-17.7.11-21H461/nx769j/tree
K=$W/.cache/fakeroot
echo "== public-entitlements-header.patch 全文 =="
cat /root/unixnu/UniXNU-NX769J/patches/xnu/public-entitlements-header.patch
echo
echo "== series 里有没有它 =="
grep -n "public-entitlements-header" /root/unixnu/UniXNU-NX769J/patches/xnu/series
echo
echo "== fakeroot 头文件 =="
ls $K/usr/include 2>/dev/null | head -20
echo "-- CodeSignature --"
find $K -name 'CodeSignature' -maxdepth 6 2>/dev/null | head
echo "-- 印章文件 --"
ls -a $K | grep -i headers