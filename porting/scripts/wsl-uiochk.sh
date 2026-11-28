#!/usr/bin/env bash
S=/root/unixnu/UniXNU/out/feeds/xnu-b7545ced
D=/root/unixnu/UniXNU-NX769J/patches/xnu
echo "== UIO_STACKBUF 宏定义 =="
grep -n -A8 "define UIO_STACKBUF" "$S/bsd/sys/uio_internal.h"
echo
echo "== 10063 里还有没有裸 uio_stackbuf_t 数组 =="
grep -rn "uio_stackbuf_t uio_buf\[" "$S/bsd" | head
echo
echo "== source-machine-layer 逐 hunk 试打 =="
rm -rf /tmp/sml && cp -a "$S" /tmp/sml && cd /tmp/sml && rm -rf .git
patch -p1 --forward --batch --reject-file=- < "$D/source-machine-layer.patch" 2>&1 | tail -25