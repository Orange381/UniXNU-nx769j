#!/usr/bin/env bash
echo "== 找 VerifiedBlockPolicy.h =="
find /root/unixnu -name 'VerifiedBlockPolicy.h' 2>/dev/null | head -5
echo
echo "== 该头里的结构定义 =="
F=$(find /root/unixnu -name 'VerifiedBlockPolicy.h' 2>/dev/null | head -1)
[ -n "$F" ] && sed -n '1,60p' "$F"