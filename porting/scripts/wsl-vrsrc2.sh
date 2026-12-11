#!/usr/bin/env bash
find /root/unixnu -maxdepth 4 -name 'build-verified-root.py' 2>/dev/null
echo "---"
T=/root/unixnu/UniXNU/out/nx769j/ipados-17.7.11-21H461/nx769j/tree
sed -n '40,100p' $T/scripts/build-verified-root.py