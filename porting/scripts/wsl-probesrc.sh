#!/usr/bin/env bash
D=/root/unixnu/UniXNU-NX769J
echo "=== probes 脚本 sources ==="
grep -n 'SOURCES\|\.cpp\|\.c\b' "$D/scripts/build-nx769j-probes.py" | sed -n '1,25p'
echo
echo "=== NativeAES 读 chosen 的写法 ==="
sed -n '28,50p' /root/unixnu/UniXNU/drivers/SoftwareAES/NativeAES.cpp
echo
echo "=== KeyStoreBoard.cpp 头部 ==="
sed -n '1,30p' "$D/package/KeyStoreBoard.cpp"