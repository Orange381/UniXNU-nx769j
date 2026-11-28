#!/usr/bin/env python3
"""Inspect a misc partition image: dump non-zero runs, look for slot metadata."""
import sys
from pathlib import Path

path = Path(sys.argv[1] if len(sys.argv) > 1 else
            r"/mnt/d/9pios/porting/dumps/raw/r1/misc.img")
data = path.read_bytes()
print(f"file={path} len={len(data)}")

# contiguous non-zero runs
runs = []
start = None
for i, b in enumerate(data):
    if b and start is None:
        start = i
    elif not b and start is not None:
        if i - start >= 4:
            runs.append((start, i))
        start = None
if start is not None:
    runs.append((start, len(data)))
print(f"non-zero runs (>=4 bytes): {len(runs)}")
for s, e in runs[:40]:
    print(f"  0x{s:06x}..0x{e:06x}  len={e-s}")

def dump(off, n=96):
    chunk = data[off:off+n]
    print(f"--- 0x{off:x} ---")
    for i in range(0, len(chunk), 16):
        row = chunk[i:i+16]
        hexs = " ".join(f"{b:02x}" for b in row)
        asc = "".join(chr(b) if 32 <= b < 127 else "." for b in row)
        print(f"  {off+i:08x}  {hexs:<47}  {asc}")

for off in (0, 0x3800, 0x8000):
    dump(off, 128)
dump(len(data) - 64, 64)

# bootloader_control hunt: magic BCAB little endian is 42 43 41 42
magic = b"BCAB"
pos = data.find(magic)
print(f"BCAB at: {pos}")
# common offsets AOSP uses
for off in (0, 2048, 4096, len(data) - 4096):
    seg = data[off:off+8]
    print(f"  probe 0x{off:x}: {seg.hex()}")
