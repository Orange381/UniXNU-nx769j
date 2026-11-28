#!/usr/bin/env bash
cd /root/unixnu/UniXNU
T=out/nx769j/ipados-17.7.11-21H461/nx769j/tree
rm -f $T/build/xnu/ios-obj/DEVELOPMENT_ARM64_BCM2837/osfmk/DEVELOPMENT/startup.o.json
echo "== 开始构建 $(date -u +%H:%M:%S) =="
./unixnu build kernel -D ../UniXNU-NX769J -j 8 > /root/unixnu/build-kernel4.log 2>&1
echo "EXIT=$?  $(date -u +%H:%M:%S)"
echo "----- 最后 20 行 -----"
tail -20 /root/unixnu/build-kernel4.log