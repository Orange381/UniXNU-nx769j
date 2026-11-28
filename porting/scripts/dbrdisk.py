#!/usr/bin/env python3
"""Unpack/repack UniXNU DBRDISK1 packed Data seeds.

The format is DarwinBoot's "lossless zero-page packing"
(drivers/DarwinBoot/Test/packed_ramdisk.py): a 32-byte header
    magic 'DBRDISK1', u32 version, u32 page, u64 logical, u64 count
followed by `count` extents of (u64 offset, u64 length) and then the
extent payloads back to back. Every extent is page aligned and the
payload holds only the bytes of that range, so a mostly empty disk packs
to a handful of kilobytes.

    python3 dbrdisk.py unpack seed.dbr raw.img
    python3 dbrdisk.py pack raw.img seed.dbr
    python3 dbrdisk.py info seed.dbr
"""
import struct
import sys
from pathlib import Path

PAGE = 4096
MAGIC = b'DBRDISK1'


def read_packed(path: Path):
    blob = path.read_bytes()
    if len(blob) < 32:
        raise SystemExit(f'{path}: too short for a DBRDISK1 header')
    magic, version, page, logical, count = struct.unpack_from('<8sIIQQ', blob)
    if magic != MAGIC:
        raise SystemExit(f'{path}: not a DBRDISK1 seed (magic {magic!r})')
    if version != 1 or page != PAGE:
        raise SystemExit(f'{path}: unsupported version {version} / page {page}')
    if count > (len(blob) - 32) // 16:
        raise SystemExit(f'{path}: extent table overruns the file')
    cursor = 32 + 16 * count
    extents = []
    end = 0
    for index in range(count):
        offset, length = struct.unpack_from('<QQ', blob, 32 + 16 * index)
        if (offset | length) % PAGE or offset < end or offset + length > logical:
            raise SystemExit(f'{path}: extent {index} is out of order or misaligned')
        data = blob[cursor:cursor + length]
        if len(data) != length:
            raise SystemExit(f'{path}: extent {index} payload is truncated')
        extents.append((offset, data))
        end = offset + length
        cursor += length
    if cursor != len(blob):
        raise SystemExit(f'{path}: {len(blob) - cursor} trailing bytes')
    return logical, extents


def cmd_unpack(src: Path, dst: Path):
    logical, extents = read_packed(src)
    with open(dst, 'wb') as out:
        out.truncate(logical)
        for offset, data in extents:
            out.seek(offset)
            out.write(data)
    print(f'{src} -> {dst}: logical {logical} bytes, {len(extents)} extents')


def cmd_pack(src: Path, dst: Path):
    size = src.stat().st_size
    if size % PAGE:
        raise SystemExit(f'{src}: size {size} is not page aligned')
    extents = []
    with open(src, 'rb') as raw:
        offset = 0
        while offset < size:
            raw.seek(offset)
            page = raw.read(PAGE)
            if len(page) != PAGE:
                break
            if any(page):
                start = offset
                run = bytearray(page)
                offset += PAGE
                while offset < size:
                    raw.seek(offset)
                    nxt = raw.read(PAGE)
                    if len(nxt) != PAGE or not any(nxt):
                        break
                    run += nxt
                    offset += PAGE
                extents.append((start, bytes(run)))
            else:
                offset += PAGE
    header = struct.pack('<8sIIQQ', MAGIC, 1, PAGE, size, len(extents))
    table = b''.join(struct.pack('<QQ', o, len(d)) for o, d in extents)
    payload = b''.join(d for _, d in extents)
    blob = header + table + payload
    if len(blob) > 256 * 1024 ** 2:
        raise SystemExit(f'{dst}: packed image would be {len(blob)} bytes (limit 256 MiB)')
    dst.write_bytes(blob)
    print(f'{src} -> {dst}: {len(extents)} extents, {len(blob)} bytes packed, {size} bytes logical')


def cmd_info(src: Path):
    logical, extents = read_packed(src)
    nonzero = sum(len(d) for _, d in extents)
    print(f'{src}: logical {logical} bytes ({logical // PAGE} pages), '
          f'{len(extents)} extents, {nonzero} bytes with content, '
          f'{src.stat().st_size} bytes on disk')
    for index, (offset, data) in enumerate(extents[:16]):
        print(f'  extent {index}: offset {offset:#x} length {len(data)}')
    if len(extents) > 16:
        print(f'  ... {len(extents) - 16} more')


def main(argv):
    if len(argv) < 3:
        raise SystemExit(__doc__)
    command, first = argv[1], Path(argv[2])
    if command == 'unpack' and len(argv) == 4:
        cmd_unpack(first, Path(argv[3]))
    elif command == 'pack' and len(argv) == 4:
        cmd_pack(first, Path(argv[3]))
    elif command == 'info':
        cmd_info(first)
    else:
        raise SystemExit(__doc__)


if __name__ == '__main__':
    main(sys.argv)
