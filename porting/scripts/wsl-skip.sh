#!/usr/bin/env bash
U=/root/unixnu/UniXNU
echo "== 谁打印 'kernel: XNU' =="
grep -rn "kernel: XNU" $U --include=*.py | head
echo
echo "== 该文件里 kernel 步骤的跳过条件 =="
F=$(grep -rln "kernel: XNU" $U --include=*.py | head -1)
echo "FILE=$F"
grep -n "XNU\b\|skip\|up.to.date\|already\|exists()" "$F" | head -40