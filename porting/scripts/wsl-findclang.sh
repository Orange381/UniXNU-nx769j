#!/usr/bin/env bash
echo "== /opt/unixnu-linux 布局 =="
ls /opt/unixnu-linux
echo
echo "== 找 clang =="
find /opt/unixnu-linux -maxdepth 3 -name 'clang*' -type f 2>/dev/null | head
echo
echo "== llvm/bin 前 15 =="
ls /opt/unixnu-linux/llvm/bin 2>/dev/null | head -15
echo
echo "== xcrun 指向 =="
head -5 /usr/bin/xcrun 2>/dev/null
echo
echo "== 用工具链 clang 试 builtin =="
C=$(ls /opt/unixnu-linux/llvm/bin/clang 2>/dev/null | head -1)
echo "clang=$C"
[ -n "$C" ] && $C -c -o /tmp/b.o /tmp/b.c 2>&1 | head -5