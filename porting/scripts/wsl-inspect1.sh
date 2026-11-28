#!/usr/bin/env bash
R=/mnt/d/9pios/porting/dumps/raw/r1
cd "$R" || exit 1
ls -l
echo "=== sha256 ==="
sha256sum *.img
echo "=== uefi_a head ==="
xxd -l 128 uefi_a.img
echo "=== find FAT/FS signature ==="
python3 - <<'PY'
import pathlib
b = pathlib.Path('/mnt/d/9pios/porting/dumps/raw/r1/uefi_a.img').read_bytes()
for sig in (b'FAT12   ', b'FAT16   ', b'FAT32   ', b'_FVH', b'MSDOS5.0'):
    idx = b.find(sig)
    print(sig, '->', idx)
PY
echo "=== vendor_boot header ==="
xxd -l 128 vendor_boot_a.img