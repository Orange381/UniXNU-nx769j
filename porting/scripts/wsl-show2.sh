#!/usr/bin/env bash
D=/root/unixnu/UniXNU-NX769J/patches/xnu
S=/root/unixnu/UniXNU/out/feeds/xnu-b7545ced
echo "########## apple-only-cpu-tunables.patch ##########"
cat "$D/apple-only-cpu-tunables.patch"
echo
echo "########## start.s 里 common_start 附近（10063）##########"
grep -n "common_start:" "$S/osfmk/arm64/start.s" | head
L=$(grep -n "common_start:" "$S/osfmk/arm64/start.s" | head -1 | cut -d: -f1)
[ -n "$L" ] && sed -n "$((L-6)),$((L+14))p" "$S/osfmk/arm64/start.s"