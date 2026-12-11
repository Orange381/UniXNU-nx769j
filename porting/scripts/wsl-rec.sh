#!/usr/bin/env bash
T=/root/unixnu/UniXNU/out/nx769j/ipados-17.7.11-21H461/nx769j/tree
echo -n "startup.o.json: "; ls -l $T/build/xnu/ios-obj/DEVELOPMENT_ARM64_BCM2837/osfmk/DEVELOPMENT/startup.o.json 2>&1 | tail -1
echo -n "clock.h(Headers): "; ls $T/.cache/fakeroot/System/Library/Frameworks/Kernel.framework/Versions/A/Headers/kern/clock.h 2>&1 | tail -1
echo -n "clock.h(PrivateHeaders): "; ls $T/.cache/fakeroot/System/Library/Frameworks/Kernel.framework/Versions/A/PrivateHeaders/kern/clock.h 2>&1 | tail -1
echo -n "link.filelist: "; ls $T/build/xnu/ios-obj/DEVELOPMENT_ARM64_BCM2837/link.filelist 2>&1 | tail -1
echo
echo "== bootstrap 链接段脚本 =="
sed -n '70,100p' $T/scripts/build-xnu-4k-baseline.sh