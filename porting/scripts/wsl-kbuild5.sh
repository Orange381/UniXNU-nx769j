#!/usr/bin/env bash
cd /root/unixnu/UniXNU
O=out/nx769j/ipados-17.7.11-21H461/nx769j/tree/build/xnu/ios-obj/DEVELOPMENT_ARM64_BCM2837/osfmk/DEVELOPMENT
echo "== 删除 startup.o 及其记录，让 make 重新编译这一份 =="
rm -f $O/startup.o $O/startup.o.json
echo "== 开始构建 $(date -u +%H:%M:%S) =="
./unixnu build kernel -D ../UniXNU-NX769J -j 8 > /root/unixnu/build-kernel5.log 2>&1
echo "EXIT=$?  $(date -u +%H:%M:%S)"
echo "----- 最后 25 行 -----"
tail -25 /root/unixnu/build-kernel5.log