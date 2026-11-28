#!/usr/bin/env bash
L=/root/unixnu/build-kernel.log
echo "行数: $(wc -l < $L)"
echo "== 所有 '== kernel:' 行 =="
grep -n "^== kernel:" $L
echo
echo "== 全部内容（前 60 行）=="
sed -n '1,60p' $L