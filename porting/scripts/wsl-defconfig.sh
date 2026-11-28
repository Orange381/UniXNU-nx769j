#!/usr/bin/env bash
set -u
echo "== 工具链内容 =="
ls /opt/unixnu-linux
echo
ls /opt/unixnu-linux/XcodeDefault.xctoolchain/usr/bin 2>/dev/null | head -20
echo
echo "== 版本 =="
/opt/unixnu-linux/bin/clang --version 2>/dev/null | head -2 || true
command -v xcrun plutil codesign ld64 lipo mig iig 2>/dev/null
echo
cd /root/unixnu/UniXNU || exit 1
echo "== 选择 defconfig =="
./unixnu defconfig nx769j_defconfig -D ../UniXNU-NX769J 2>&1 | tail -20
echo
echo "== status =="
./unixnu status 2>&1 | tail -40