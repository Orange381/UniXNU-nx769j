#!/usr/bin/env bash
D=/root/unixnu/UniXNU-NX769J/patches/xnu
S=/root/unixnu/UniXNU/out/feeds/xnu-b7545ced
echo "===== start.s 30-40 ====="
sed -n '30,40p' "$S/osfmk/arm64/start.s"
echo "===== start.s 780,800 ====="
sed -n '780,800p' "$S/osfmk/arm64/start.s"
echo
echo "===== uio 补丁前 3 个 hunk 正文 ====="
sed -n '1,66p' "$D/linux-clang-uio-stackbuf-align.patch"
echo "===== uio_internal.h 165-180（10063）====="
sed -n '165,180p' "$S/bsd/sys/uio_internal.h"
echo "===== decmpfs.c 510-522（10063）====="
sed -n '510,522p' "$S/bsd/kern/decmpfs.c"