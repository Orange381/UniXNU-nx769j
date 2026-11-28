#!/usr/bin/env bash
# 检查 WSL 里的工具链是否齐全（只读检查，不安装任何东西）
echo "== 工具 =="
for t in gdisk sgdisk dtc mkfs.vfat mcopy mcopy jq nasm iasl qemu-img git curl unzip bc clang ld.lld python3 cmake ninja; do
  p=$(command -v "$t" 2>/dev/null || echo MISSING)
  printf '%-10s %s\n' "$t" "$p"
done
echo
echo "== apt 源 =="
grep -h URIs /etc/apt/sources.list.d/ubuntu.sources
echo
echo "== CA 证书数 =="
ls /usr/share/ca-certificates/mozilla 2>/dev/null | wc -l
echo
echo "== 磁盘 =="
df -h / | tail -1
