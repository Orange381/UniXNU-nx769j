#!/usr/bin/env bash
cd /root/unixnu/UniXNU
./unixnu defconfig nx769j_defconfig -D ../UniXNU-NX769J 2>&1 | tail -3
C=out/nx769j/ipados-17.7.11-21H461/nx769j/.config
echo "gpu 引用数: $(grep -c 'nx769j-gpu' "$C")"
echo "mockfs: $(grep -c 'MOCKFS' "$C")"