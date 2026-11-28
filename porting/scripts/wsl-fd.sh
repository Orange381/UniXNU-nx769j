#!/usr/bin/env bash
set -u
FD=/root/unixnu/uefi-sheng/Build/nx769jPkg/DEBUG_CLANGPDB/FV/SILICIUM_UEFI.fd
ls -l "$FD"
echo "size=$(( $(stat -c%s "$FD") )) hex=$(printf '0x%x' $(stat -c%s "$FD"))"
sha256sum "$FD"
echo "=== first 64 bytes ==="
xxd -l 64 "$FD"
echo "=== _FVH offsets ==="
grep -abo "_FVH" "$FD" | head
echo "=== FFS count (rough: FILE GUID count via _FVH sections) ==="
echo "=== board.toml fd size ==="
grep -n "ufei_fd\|uefi_fd" -A3 /root/unixnu/UniXNU-NX769J/board.toml | head -10