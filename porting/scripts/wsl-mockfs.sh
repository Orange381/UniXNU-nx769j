#!/usr/bin/env bash
T=/root/unixnu/UniXNU/out/nx769j/ipados-17.7.11-21H461/nx769j/tree
grep -n 'MOCKFS' "$T/scripts/build-xnu-4k-baseline.sh"
echo "=== 760-795 ==="
sed -n '760,795p' "$T/scripts/build-xnu-4k-baseline.sh"
echo "=== 是否存在该文件 ==="
ls -l "$T"/build/*mockfs* 2>/dev/null || echo "no build/*mockfs*"