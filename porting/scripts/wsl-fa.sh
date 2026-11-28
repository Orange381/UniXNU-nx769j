#!/usr/bin/env bash
S=/root/unixnu/UniXNU/out/feeds/xnu-b7545ced
D=/root/unixnu/UniXNU-NX769J/patches/xnu
echo "== source-machine-layer 全文 =="
cat "$D/source-machine-layer.patch"
echo
echo "== files.arm64 1-45（10063）=="
sed -n '1,45p' "$S/osfmk/conf/files.arm64"