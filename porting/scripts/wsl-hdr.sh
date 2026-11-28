#!/usr/bin/env bash
set -u
python3 - <<'EOF'
import struct
p='/mnt/d/9pios/porting/out/boot.img'
f=open(p,'rb')
d=f.read(4096)
magic=d[:8]
k,ka,rs,ra,ss,sa,ta,ps,hv,osv = struct.unpack_from('<IIIIIIIII',d,8)
print('magic',magic)
print('header_version',hv,'page_size',ps)
print('kernel_size',k,'ramdisk_size',rs)
print('os_version',hex(osv))
print('bytes',f.seek(0,2))
EOF