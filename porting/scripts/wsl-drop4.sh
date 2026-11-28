#!/usr/bin/env bash
set -u
D=/root/unixnu/UniXNU-NX769J
cd "$D" || exit 1
git mv patches/xnu/linux-clang-uio-stackbuf-align.patch patches/xnu/obsolete/
sed -i '\|^linux-clang-uio-stackbuf-align.patch$|d' patches/xnu/series
python3 - <<'PY'
p = '/root/unixnu/UniXNU-NX769J/patches/xnu/obsolete/README.md'
s = open(p).read()
row = "| `linux-clang-uio-stackbuf-align.patch` | Adds `__attribute__((aligned(_Alignof(union iovecs))))` to every `uio_stackbuf_t uio_buf[...]` stack buffer. 10063 replaced all of them with the `UIO_STACKBUF(name, niov)` macro (`bsd/sys/uio_internal.h:207`), which declares a `uint64_t` array — already aligned, and no bare `uio_stackbuf_t uio_buf[` remains anywhere under `bsd/`. |\n"
s = s.rstrip('\n') + '\n' + row
open(p, 'w').write(s)
PY
echo "series 行数: $(wc -l < patches/xnu/series)"
echo "obsolete 目录: $(ls patches/xnu/obsolete | tr '\n' ' ')"