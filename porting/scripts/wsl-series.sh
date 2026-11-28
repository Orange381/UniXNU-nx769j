#!/usr/bin/env bash
D=/root/unixnu/UniXNU-NX769J
U=/root/unixnu/UniXNU
S=/root/unixnu/UniXNU-sm8550-common
echo "== device series 行数 =="
wc -l $D/patches/xnu/series
echo "== device series 前 15 行 =="
head -15 $D/patches/xnu/series
echo
echo "== device 本地 os-profiles 结构 =="
find $D/os-profiles -maxdepth 2 | head -20
echo
echo "== 共享 series（arch / soc / os）=="
for s in $U/patches/xnu/series $S/patches/xnu/series $U/profiles/os/ipados-17.7.11-21H461/patches/xnu/series; do
  if [ -f "$s" ]; then echo "--- $s ($(wc -l < $s) 行)"; head -6 "$s"; else echo "--- $s (不存在)"; fi
done
echo
echo "== UniXNU/profiles =="
ls $U/profiles
ls $U/profiles/arch 2>/dev/null