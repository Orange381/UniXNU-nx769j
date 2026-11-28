#!/usr/bin/env bash
D=/root/unixnu/UniXNU-NX769J
echo "== kIODirection 与 kIOMemory* 同处一行的地方 =="
grep -rn "kIODirection[A-Za-z]* *| *kIOMemory\|kIOMemory[A-Za-z]* *| *kIODirection" $D/package | wc -l
grep -rln "kIODirection[A-Za-z]* *| *kIOMemory\|kIOMemory[A-Za-z]* *| *kIODirection" $D/package
echo
echo "== 各 archive 脚本编译标志里有没有 -Wno- =="
grep -rn "Wno-\|-Werror" $D/scripts/build-nx769j-display.py | head -10