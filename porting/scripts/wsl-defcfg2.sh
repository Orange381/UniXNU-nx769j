#!/usr/bin/env bash
cd /root/unixnu/UniXNU
./unixnu defconfig --help 2>&1 | head -20
echo "=== 删掉旧 .config 重生成 ==="
rm -f out/nx769j/ipados-17.7.11-21H461/nx769j/.config
./unixnu defconfig -D ../UniXNU-NX769J 2>&1 | tail -3
grep -c 'nx769j-gpu' out/nx769j/ipados-17.7.11-21H461/nx769j/.config