#!/usr/bin/env bash
set -u
DEV=/root/unixnu/UniXNU-NX769J
SRC=/root/unixnu/UniXNU/out/feeds/xnu-b7545ced
WORK=/tmp/xnu-diag
rm -rf "$WORK"; cp -a "$SRC" "$WORK"; rm -rf "$WORK/.git"
cd "$WORK" || exit 1
# 先按顺序把能打的打上，再单独诊断失败的那 6 个
for p in $(cut -f2 /root/unixnu/patchcheck.tsv | head -0); do :; done
awk -F'\t' '$1=="OK"{print $2}' /root/unixnu/patchcheck.tsv > /tmp/ok.list
while read -r p; do patch -p1 --forward --batch --no-backup-if-mismatch -i "$DEV/patches/xnu/$p" >/dev/null 2>&1; done < /tmp/ok.list

for p in apple-only-cpu-tunables.patch source-machine-layer.patch linux-clang-uio-stackbuf-align.patch linux-clang-kalloc-pointee-type.patch linux-clang-iorpc-kernel-content.patch xnu-8796-arm64-kpc-backend.patch; do
  echo "===== $p ====="
  grep -E '^(\+\+\+|---|@@)' "$DEV/patches/xnu/$p" | head -8
  echo "--- 试打输出 ---"
  patch -p1 --forward --batch --dry-run -i "$DEV/patches/xnu/$p" 2>&1 | grep -vE '^Hunk|^patching' | head -8
  echo
done
rm -rf "$WORK"