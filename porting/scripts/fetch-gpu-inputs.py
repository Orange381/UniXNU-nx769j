#!/usr/bin/env python3
"""Populate the NX769J GPU inputs: .cache/gpu-firmware (from the stock vendor image) and
.cache/adreno-source (Linux v6.16 files pinned in scripts/data/nx769j-adreno-inputs.json).

Firmware comes from the already-extracted EROFS tree; the Linux tree is fetched from
raw.githubusercontent through the ghfast mirror and every file is checked against its pin.
"""
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

DEVICE = Path('/root/unixnu/UniXNU-NX769J')
PINS = json.loads((DEVICE / 'scripts/data/nx769j-adreno-inputs.json').read_text())
FIRMWARE = DEVICE / '.cache/gpu-firmware'
CACHE = DEVICE / '.cache/adreno-source'
EXTRACT = Path('/root/nx769j/vendor-extract/firmware')
MIRROR = 'https://ghfast.top/https://raw.githubusercontent.com/torvalds/linux/{tag}/{path}'


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    FIRMWARE.mkdir(parents=True, exist_ok=True)
    for name, pin in PINS['firmware']['files'].items():
        src = EXTRACT / name
        dst = FIRMWARE / name
        if src.is_file() and sha(src) == pin['sha256']:
            shutil.copyfile(src, dst)
        if not dst.is_file() or dst.stat().st_size != pin['bytes'] or sha(dst) != pin['sha256']:
            print(f'firmware {name}: MISSING or MISMATCH')
            return 1
        print(f'firmware {name}: {pin["bytes"]} bytes ok')

    tag = PINS['linux']['tag']
    for name, digest in PINS['linux']['files'].items():
        dst = CACHE / name
        if dst.is_file() and sha(dst) == digest:
            print(f'linux {name}: cached')
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        url = MIRROR.format(tag=tag, path=name)
        print(f'linux {name}: fetching {url}')
        rc = subprocess.run(['curl', '-fsSL', '--retry', '3', '-o', str(dst), url]).returncode
        if rc != 0:
            print(f'linux {name}: curl failed ({rc})')
            return 1
        got = sha(dst)
        if got != digest:
            print(f'linux {name}: sha256 {got} != pin {digest}')
            return 1
        print(f'linux {name}: {dst.stat().st_size} bytes ok')
    print('all GPU inputs present and pinned')
    return 0


if __name__ == '__main__':
    sys.exit(main())
