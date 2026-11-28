#!/usr/bin/env bash
U=/root/unixnu/UniXNU
echo "=== 哪些上游补丁动这个文件 ==="
grep -rln 'kern_memorystatus_freeze' "$U/patches/xnu/" | head
echo
echo "=== published-freezer-condition.patch 的 hunk 头 ==="
grep -n '^@@\|^+++\|^---' "$U/patches/xnu/published-freezer-condition.patch" | head -20
echo
echo "=== 它改的具体内容 ==="
sed -n '1,60p' "$U/patches/xnu/published-freezer-condition.patch"