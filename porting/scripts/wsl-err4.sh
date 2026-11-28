#!/usr/bin/env bash
F=/root/unixnu/UniXNU/out/feeds/xnu-b7545ced
echo "== feeds 基本信息 =="
git -C $F log --oneline -3
echo "remote: $(git -C $F remote -v | head -1)"
echo
echo "== 该文件历史 =="
git -C $F log --oneline -3 -- bsd/kern/kern_memorystatus_freeze.c
echo
echo "== 工作区是否干净 =="
git -C $F status --porcelain | head
echo
echo "== 全树还有多少处 '&& ||' 这种畸形 =="
grep -rn "&& ||" $F --include=*.c --include=*.h | head -10
echo
echo "== 有没有 'IOS && XNU' =="
grep -rn "XNU_TARGET_OS_IOS &&" $F --include=*.c | head -10