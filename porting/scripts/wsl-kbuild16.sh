#!/usr/bin/env bash
cd /root/unixnu/UniXNU
echo "== 开始构建 $(date -u +%H:%M:%S) =="
./unixnu build kernel -D ../UniXNU-NX769J -j 8 > /root/unixnu/build-kernel16.log 2>&1
echo "EXIT=$?  $(date -u +%H:%M:%S)"
echo "----- 最后 30 行 -----"
tail -30 /root/unixnu/build-kernel16.log