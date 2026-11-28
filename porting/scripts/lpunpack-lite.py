#!/usr/bin/env python3
"""List and extract logical partitions from an Android super image.

`lpunpack` is not packaged for Ubuntu (only simg2img is), and the only thing we
need from the stock super is the vendor firmware directory for the Adreno 750,
so this parses liblp metadata directly and copies linear extents verbatim.

Layout (all little endian):
  [0, 4096)                      reserved
  [4096, 8192)                   LpMetadataGeometry
  [8192, 12288)                  backup geometry
  [12288, ...)                   metadata slot 0

Usage:
  lpunpack-lite.py list   /mnt/d/9pios/stock/super.img
  lpunpack-lite.py show   /mnt/d/9pios/stock/super.img vendor
  lpunpack-lite.py extract /mnt/d/9pios/stock/super.img vendor /root/super-out
"""
from __future__ import annotations

import pathlib
import struct
import sys

GEOMETRY_MAGIC = 0x616C4467
HEADER_MAGIC = 0x414C5030
RESERVED = 4096
GEOMETRY_SIZE = 4096
# Primary geometry at 4096, its backup at 8192, metadata slot 0 at 12288.
METADATA_START = RESERVED + 2 * GEOMETRY_SIZE
BLOCK = 4096


def read_geometry(image: pathlib.Path) -> tuple[int, int, int]:
    with image.open('rb') as fh:
        fh.seek(RESERVED)
        geometry = fh.read(GEOMETRY_SIZE)
    magic, struct_size = struct.unpack_from('<II', geometry, 0)
    if magic != GEOMETRY_MAGIC:
        raise SystemExit(f'bad geometry magic 0x{magic:08x}')
    max_size, slots, block = struct.unpack_from('<III', geometry, 40)
    print(f'geometry: struct_size={struct_size} max_size={max_size} slots={slots} block={block}', file=sys.stderr)
    return max_size, slots, block


class Metadata:
    def __init__(self, raw: bytes) -> None:
        magic, major, minor, header_size = struct.unpack_from('<IHHI', raw, 0)
        if magic != HEADER_MAGIC:
            raise SystemExit(f'bad metadata magic 0x{magic:08x} at slot 0')
        self.major, self.minor = major, minor
        # header: magic4 major2 minor2 size4 checksum32 tables_size4 checksum32 => 80
        tables_size = struct.unpack_from('<I', raw, 44)[0]
        self.tables = raw[header_size:header_size + tables_size]
        self.desc = [struct.unpack_from('<III', raw, 80 + 12 * i) for i in range(4)]

    def entries(self, index: int) -> list[bytes]:
        offset, count, size = self.desc[index]
        return [self.tables[offset + i * size: offset + (i + 1) * size] for i in range(count)]

    def partitions(self) -> list[tuple[str, int, int, int]]:
        out = []
        for entry in self.entries(0):
            name = entry[:36].split(b'\x00', 1)[0].decode('utf-8', 'replace')
            attributes, first, count, group = struct.unpack_from('<IIII', entry, 36)
            out.append((name, first, count, group))
        return out

    def extents(self) -> list[tuple[int, int, int, int]]:
        out = []
        for entry in self.entries(1):
            num_sectors, target_type, target_data, target_source = struct.unpack_from('<QIII', entry, 0)
            out.append((num_sectors, target_type, target_data, target_source))
        return out


def load(image: pathlib.Path) -> Metadata:
    max_size, _slots, _block = read_geometry(image)
    with image.open('rb') as fh:
        fh.seek(METADATA_START)
        raw = fh.read(max_size)
    return Metadata(raw)


def main() -> None:
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    image = pathlib.Path(sys.argv[1])
    cmd = sys.argv[2]
    meta = load(image)
    parts = meta.partitions()
    if cmd == 'list':
        for name, first, count, group in parts:
            sectors = sum(e[0] for e in meta.extents()[first:first + count])
            print(f'{name:20s} {sectors * BLOCK / (1 << 20):9.1f} MiB  group={group}')
        return
    if len(sys.argv) < 4:
        raise SystemExit(__doc__)
    name = sys.argv[3]
    match = [p for p in parts if p[0] == name]
    if not match:
        raise SystemExit(f'partition {name} not found')
    _name, first, count, _group = match[0]
    extents = meta.extents()[first:first + count]
    if cmd == 'show':
        total = 0
        for num_sectors, target_type, target_data, _source in extents:
            print(f'extent sectors={num_sectors} type={target_type} start_sector={target_data}')
            total += num_sectors
        print(f'total {total * BLOCK} bytes')
        return
    if cmd != 'extract' or len(sys.argv) < 5:
        raise SystemExit(__doc__)
    outdir = pathlib.Path(sys.argv[4])
    outdir.mkdir(parents=True, exist_ok=True)
    out = outdir / f'{name}.img'
    written = 0
    with image.open('rb') as src, out.open('wb') as dst:
        for num_sectors, target_type, target_data, _source in extents:
            if target_type != 0:
                raise SystemExit(f'non-linear extent type {target_type}')
            src.seek(target_data * BLOCK)
            remaining = num_sectors * BLOCK
            while remaining:
                chunk = src.read(min(remaining, 1 << 24))
                if not chunk:
                    raise SystemExit('short read')
                dst.write(chunk)
                remaining -= len(chunk)
                written += len(chunk)
    print(f'{name}: {written} bytes -> {out}')


if __name__ == '__main__':
    main()
