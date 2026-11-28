#!/usr/bin/env bash
set -o pipefail
cd /root/unixnu/UniXNU
T=out/nx769j/ipados-17.7.11-21H461/nx769j/tree
echo "== 删除陈旧编译记录，强制重跑 bootstrap pass =="
rm -f $T/build/xnu/ios-obj/DEVELOPMENT_ARM64_BCM2837/osfmk/DEVELOPMENT/startup.o.json
ls $T/build/xnu/ios-obj/DEVELOPMENT_ARM64_BCM2837/osfmk/DEVELOPMENT/startup.o.json 2>&1 | tail -1
echo "== 开始构建 $(date -u +%H:%M:%S) =="
./unixnu build kernel -D ../UniXNU-NX769J -j 8 > /root/unixnu/build-kernel3.log 2>&1
echo "EXIT=$?  $(date -u +%H:%M:%S)"
echo "----- 最后 25 行 -----"
tail -25 /root/unixnu/build-kernel3.log