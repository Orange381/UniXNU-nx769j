#!/usr/bin/env bash
set -u
cd /root/unixnu/UniXNU-NX769J || exit 1
for f in linux-clang-uio-stackbuf-align.patch linux-clang-kalloc-pointee-type.patch linux-clang-iorpc-kernel-content.patch xnu-8796-arm64-kpc-backend.patch; do
  sed -i "\|^$f\$|d" patches/xnu/series
done
echo "series 行数: $(wc -l < patches/xnu/series)"
echo "obsolete: $(ls patches/xnu/obsolete | wc -l) 个文件"