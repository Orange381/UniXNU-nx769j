#!/usr/bin/env bash
K=/root/unixnu/UniXNU/out/nx769j/ipados-17.7.11-21H461/nx769j/kernel
ls -l "$K"/kernel.macho 2>/dev/null
python3 - <<'PY'
import pathlib
p = pathlib.Path('/root/unixnu/UniXNU/out/nx769j/ipados-17.7.11-21H461/nx769j/kernel/kernel.macho')
if p.is_file():
    b = p.read_bytes()
    import struct
    magic = struct.unpack_from('>I', b, 0)[0]
    print('size=%d bytes (%.1f MiB) magic=0x%08x' % (len(b), len(b)/1048576, magic))
PY
echo "=== link.filelist 行数 ==="
wc -l /root/unixnu/UniXNU/out/nx769j/ipados-17.7.11-21H461/nx769j/tree/build/xnu/ios-obj/DEVELOPMENT_ARM64_BCM2837/link.filelist