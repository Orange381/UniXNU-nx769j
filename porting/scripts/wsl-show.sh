#!/usr/bin/env bash
D=/root/unixnu/UniXNU-NX769J/patches/xnu
echo "===== linux-clang-iorpc-kernel-content.patch（全文）====="
cat "$D/linux-clang-iorpc-kernel-content.patch"
echo
echo "===== 10063 的 IOKit/IORPC.h 附近 ====="
sed -n '215,240p' /root/unixnu/UniXNU/out/feeds/xnu-b7545ced/iokit/IOKit/IORPC.h