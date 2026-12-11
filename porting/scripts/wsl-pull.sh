#!/usr/bin/env bash
set -u
O=/root/unixnu/UniXNU/out/nx769j/ipados-17.7.11-21H461/nx769j
D=/mnt/d/9pios/porting/out
mkdir -p "$D"
cp -f "$O/boot/boot.img" "$D/boot.img"
cp -f "$O/payload/payload.img" "$D/payload.img"
cp -f "$O/kernel/kernel.macho" "$D/kernel.macho"
cd "$D" && sha256sum boot.img payload.img kernel.macho
ls -l "$D"
echo "=== boot header ==="
python3 - <<'EOF'
import struct
p='/mnt/d/9pios/porting/out/boot.img'
d=open(p,'rb').read(4096)
magic,kernel_size,kernel_addr,ramdisk_size,ramdisk_addr,second_size,second_addr,tags_addr,page_size,header_version,os_version=struct.unpack_from('<8sIIIIIIIII',d,0)[:11]
print('magic',magic,'hdr_ver',header_version,'page',page_size)
print('kernel_size',kernel_size,'ramdisk_size',ramdisk_size,'os_version',hex(os_version))
EOF