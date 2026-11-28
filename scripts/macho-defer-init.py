#!/usr/bin/env python3
"""Defer a C++ TU's static initializer without a MachO-capable objcopy.

`build-sheng-source-storage.py` uses

    llvm-objcopy --remove-section=__DATA,__mod_init_func \
                 --globalize-symbol=__GLOBAL__sub_I_IOBlockStorageDevice.cpp in.o late.o

LLVM's objcopy refuses both options for MachO. This tool does the same two
edits directly on the Mach-O object:

  * the __DATA,__mod_init_func section becomes size 0 (its bytes stay in the
    file, unreferenced), so the linked kernel has an empty init array and the
    metaclass constructor does not run during kernel startup;
  * the __GLOBAL__sub_I_* symbol loses N_PEXT and gains N_EXT, so the source
    storage adapter can call it explicitly after the storage family is up.

Usage: macho-defer-init.py <input.o> <output.o> <symbol>
"""
from __future__ import annotations

import struct
import sys
from pathlib import Path

MH_MAGIC_64 = 0xFEEDFACF
LC_SEGMENT_64 = 0x19
LC_SYMTAB = 0x2
N_EXT = 0x01
N_PEXT = 0x10


def align(value: int, boundary: int) -> int:
    return (value + boundary - 1) // boundary * boundary


def patch(data: bytearray, symbol: str) -> tuple[bool, bool]:
    magic, _, _, _, ncmds, sizeofcmds, _, _ = struct.unpack_from("<IiiIIIII", data, 0)
    if magic != MH_MAGIC_64:
        raise SystemExit(f"not a 64-bit Mach-O object: magic 0x{magic:08x}")

    offset = 32
    removed = False
    globalized = False
    symtab = None
    for _ in range(ncmds):
        cmd, cmdsize = struct.unpack_from("<II", data, offset)
        if cmd == LC_SEGMENT_64:
            nsects = struct.unpack_from("<I", data, offset + 64)[0]
            sect = offset + 72
            for _s in range(nsects):
                sectname = bytes(data[sect:sect + 16]).split(b"\0", 1)[0]
                sect_seg = bytes(data[sect + 16:sect + 32]).split(b"\0", 1)[0]
                if sect_seg == b"__DATA" and sectname == b"__mod_init_func":
                    # section_64: ..., size @+40 (u64), offset @+48 (u32)
                    struct.pack_into("<Q", data, sect + 40, 0)
                    struct.pack_into("<I", data, sect + 48, 0)
                    removed = True
                sect += 80
        elif cmd == LC_SYMTAB:
            symtab = offset
        offset += cmdsize

    if symtab is not None:
        symoff, nsyms, stroff = struct.unpack_from("<III", data, symtab + 8)
        needle = symbol.encode()
        for index in range(nsyms):
            entry = symoff + index * 16
            strx, ntype, nsect, ndesc = struct.unpack_from("<IBBH", data, entry)
            start = stroff + strx
            end = data.index(b"\0", start)
            if bytes(data[start:end]) == needle:
                # nlist_64: n_type @+4. External, not private.
                struct.pack_into("<B", data, entry + 4, (ntype & ~N_PEXT) | N_EXT)
                globalized = True
    return removed, globalized


def main(argv: list[str]) -> int:
    if len(argv) != 4:
        print(__doc__.strip().splitlines()[-1])
        return 2
    source, target, symbol = Path(argv[1]), Path(argv[2]), argv[3]
    data = bytearray(source.read_bytes())
    removed, globalized = patch(data, symbol)
    if not removed:
        print(f"{source}: __DATA,__mod_init_func not found")
        return 1
    if not globalized:
        print(f"{source}: {symbol} not found")
        return 1
    target.write_bytes(data)
    print(f"{target.name}: deferred {source.name} ({len(data)} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
