#!/usr/bin/env bash
D=/root/unixnu/UniXNU-NX769J/patches/xnu
S=/root/unixnu/UniXNU/out/feeds/xnu-b7545ced
echo "== 10063 start.s 里 APPLY_TUNABLES / tunables 相关 =="
grep -n "APPLY_TUNABLES\|tunables.s\|MIDR_EL1" "$S/osfmk/arm64/start.s" | head -20
echo
echo "== source-machine-layer 的 hunk 目标 =="
grep -n "^diff --git\|^@@" "$D/source-machine-layer.patch"
echo
echo "== uio-stackbuf-align 的 hunk 目标 =="
grep -n "^diff --git\|^@@" "$D/linux-clang-uio-stackbuf-align.patch"