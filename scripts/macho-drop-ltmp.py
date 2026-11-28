#!/usr/bin/env python3
"""Move compiler-emitted ltmp* local symbols off their sibling address.

clang-24 emits a local `ltmpN` symbol at the same address as each global
definition in some translation units. ld64 then aborts with
`Assertion addressA != addressB` because two atoms share one address. The
symbol is never referenced, so nudging its value is harmless.
"""
import struct, sys

N_EXT = 0x01
N_TYPE = 0x0e
N_STAB = 0xe0


def patch(path):
    data = bytearray(open(path, 'rb').read())
    magic, = struct.unpack_from('<I', data, 0)
    if magic != 0xfeedfacf:
        return 0
    ncmds, = struct.unpack_from('<I', data, 16)
    off, symtab = 32, None
    while ncmds:
        cmd, size = struct.unpack_from('<II', data, off)
        if cmd == 0x2:  # LC_SYMTAB
            symtab = off
        off += size
        ncmds -= 1
    if symtab is None:
        return 0
    symoff, nsyms, stroff = struct.unpack_from('<III', data, symtab + 8)
    entries = [(struct.unpack_from('<IBBH', data, symoff + i * 16), symoff + i * 16)
               for i in range(nsyms)]

    def name(entry):
        strx = entry[0]
        end = data.index(b'\0', stroff + strx)
        return bytes(data[stroff + strx:end]).decode('latin1')

    moved = 0
    seen = {}
    for (strx, ntype, nsect, ndesc), at in entries:
        if ntype & N_STAB:
            continue
        symbol = name((strx, ntype, nsect, ndesc))
        value, = struct.unpack_from('<Q', data, at + 8)
        if ntype & N_EXT:
            seen.setdefault((nsect, value), symbol)
        elif symbol.startswith('ltmp') and (nsect, value) in seen:
            struct.pack_into('<Q', data, at + 8, value + 8)
            moved += 1
    if moved:
        open(path, 'wb').write(data)
    return moved


if __name__ == '__main__':
    total = 0
    for target in sys.argv[1:]:
        total += patch(target)
    print(f'ltmp symbols moved: {total}')
