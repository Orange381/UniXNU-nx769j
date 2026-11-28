#!/usr/bin/env bash
echo "== python3 进程 =="
ps -eo pid,etime,stat,args | grep -E "setup-toolchain|clang|make|git" | grep -v grep | head
echo
echo "== 打开的 fd（前 15）=="
ls -l /proc/4988/fd 2>/dev/null | head -15
echo
echo "== 该进程的 socket =="
ss -tnp 2>/dev/null | grep 4988 | head
echo
echo "== 子进程 =="
ps --ppid 4988 -o pid,etime,args 2>/dev/null | head
echo
echo "== /tmp 新文件 =="
ls -lt /tmp | head -8