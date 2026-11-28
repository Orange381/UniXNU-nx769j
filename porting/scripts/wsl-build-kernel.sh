#!/usr/bin/env bash
cd /root/unixnu/UniXNU || exit 1
date -u +"start %H:%M:%S"
./unixnu build kernel -D ../UniXNU-NX769J -j 8 > /root/unixnu/build-kernel.log 2>&1
rc=$?
date -u +"end   %H:%M:%S"
echo "EXIT=$rc"
echo "----- 最后 30 行 -----"
tail -30 /root/unixnu/build-kernel.log