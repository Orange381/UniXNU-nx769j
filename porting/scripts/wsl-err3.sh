#!/usr/bin/env bash
R=/root/unixnu/UniXNU-NX769J
echo "== 引用 kern_memorystatus_freeze 的补丁 =="
grep -l "kern_memorystatus_freeze" $R/patches/xnu/*.patch
echo
echo "== 其中出现 XNU_TARGET_OS_WATCH 的行 =="
grep -n "XNU_TARGET_OS_WATCH" $R/patches/xnu/*.patch | head -20
echo
echo "== 原始 feeds 里该文件第 130-140 行 =="
F=/root/unixnu/UniXNU/out/feeds/xnu-b7545ced
git -C $F show HEAD:bsd/kern/kern_memorystatus_freeze.c 2>/dev/null | sed -n '130,140p'