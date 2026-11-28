#!/usr/bin/env bash
set -u
DEV=/root/unixnu/UniXNU-NX769J
SRC=/root/unixnu/UniXNU/out/feeds/xnu-b7545ced
WORK=/tmp/xnu-fuzz
rm -rf "$WORK"; cp -a "$SRC" "$WORK"; rm -rf "$WORK/.git"
cd "$WORK" || exit 1
fz=0
while IFS= read -r line; do
  p=$(echo "$line" | sed 's/[[:space:]]*$//'); [ -z "$p" ] && continue
  case "$p" in \#*) continue;; esac
  out=$(patch -p1 --forward --batch --no-backup-if-mismatch -i "$DEV/patches/xnu/$p" 2>&1)
  if echo "$out" | grep -q "fuzz"; then
    fz=$((fz+1))
    echo "FUZZ: $p  -> $(echo "$out" | grep -o 'with fuzz [0-9]*' | tr '\n' ' ')"
  fi
done < "$DEV/patches/xnu/series"
echo "带 fuzz 的补丁数: $fz"
echo
echo "== 10063 里的 IORPC.h 位置 =="
find . -name 'IORPC.h' | head
echo "== kalloc.h 关键段 =="
sed -n '815,835p' osfmk/kern/kalloc.h
echo "== files.arm64 里 kpc 相关 =="
grep -n "kpc" osfmk/conf/files.arm64 | head
rm -rf "$WORK"