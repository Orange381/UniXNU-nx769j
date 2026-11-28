#!/usr/bin/env bash
cd /root/unixnu/UniXNU
./unixnu defconfig -D ../UniXNU-NX769J 2>&1 | tail -3
echo "== 开始构建 $(date -u +%H:%M:%S) =="
./unixnu build kernel -D ../UniXNU-NX769J -j 8 > /root/unixnu/build-kernel14.log 2>&1
echo "EXIT=$?  $(date -u +%H:%M:%S)"
echo "----- 最后 25 行 -----"
tail -25 /root/unixnu/build-kernel14.log