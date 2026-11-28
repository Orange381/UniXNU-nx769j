#!/usr/bin/env bash
S=/root/unixnu/UniXNU-NX769J/scripts/build-verified-root.py
grep -n "clang\|std=\|'c++'\|x c++\|-x\b" $S | head -20
echo "--- 编译函数 ---"
grep -n "def compile\|def cxx\|subprocess" $S | head