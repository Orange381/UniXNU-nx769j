#!/usr/bin/env bash
cd /root/unixnu/UniXNU || exit 1
echo "== 顶层 =="
ls -1
echo
echo "== .gitmodules =="
if [ -f .gitmodules ]; then cat .gitmodules; else echo "(none)"; fi
echo
echo "== unixnu 入口 =="
file unixnu 2>/dev/null | cut -c1-120
head -5 unixnu 2>/dev/null
echo
echo "== docs 目录 =="
ls docs 2>/dev/null | head -30