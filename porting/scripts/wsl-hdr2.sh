#!/usr/bin/env bash
set -u
python3 - <<'EOF'
import struct
p='/mnt/d/9pios/porting/out/boot.img'
d=open(p,'rb').read(4096)
u=lambda off: struct.unpack_from('<I',d,off)[0]
print('magic', d[:8])
print('kernel_size', u(8))
print('ramdisk_size', u(16))
print('page_size', u(36))
print('header_version', u(40))
print('os_version', hex(u(44)))
import os
print('file bytes', os.path.getsize(p))
EOF