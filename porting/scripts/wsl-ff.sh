#!/usr/bin/env bash
T=/root/unixnu/UniXNU/out/nx769j/ipados-17.7.11-21H461/nx769j/tree
echo "== link.filelist 的产出点 =="
grep -rn "link.filelist" $T/scripts $T/makedefs 2>/dev/null | head -20
echo
echo "== 当前是否有 link.filelist =="
find $T/build -name 'link.filelist' 2>/dev/null | head
echo
echo "== startup.o.json =="
ls -l $T/build/xnu/ios-obj/DEVELOPMENT_ARM64_BCM2837/osfmk/DEVELOPMENT/startup.o.json 2>&1
echo
echo "== XNU_BOOTSTRAP 出现在哪 =="
grep -rn "XNU_BOOTSTRAP" $T/scripts $T/makedefs 2>/dev/null | head -20