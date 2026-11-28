#!/usr/bin/env python3
"""Point the GPU build's compile recipes at the kernel build tree.

The recipes (`bsd_init.o.json`, `IOPlatformExpert.cpo.json`) are written by the
kernel build under
  UniXNU/out/nx769j/<profile>/nx769j/tree/build/xnu/ios-obj/...
so the helper has to look there, not under the device repository.
"""
import difflib
import sys
from pathlib import Path

TARGET = Path('/root/unixnu/UniXNU-NX769J/scripts/build-nx769j-gpu.py')

OLD = """def _recipe(rel: str) -> Path:
    direct = ROOT / 'build/xnu/ios-obj/DEVELOPMENT_ARM64_BCM2837' / rel
    if direct.exists():
        return direct
    for hit in sorted((ROOT / 'out/nx769j').glob('*/nx769j/build/xnu/ios-obj/DEVELOPMENT_ARM64_BCM2837/' + rel)):
        return hit
    return direct
"""

NEW = """def _recipe(rel: str) -> Path:
    suffix = 'tree/build/xnu/ios-obj/DEVELOPMENT_ARM64_BCM2837/' + rel
    for base in (ROOT, ROOT.parent / 'UniXNU'):
        direct = base / 'build/xnu/ios-obj/DEVELOPMENT_ARM64_BCM2837' / rel
        if direct.exists():
            return direct
        for hit in sorted((base / 'out/nx769j').glob('*/nx769j/' + suffix)):
            return hit
    return ROOT / 'build/xnu/ios-obj/DEVELOPMENT_ARM64_BCM2837' / rel
"""


def main() -> int:
    text = TARGET.read_text()
    if NEW in text:
        print('already patched')
        return 0
    if text.count(OLD) != 1:
        print(f'anchor not unique: {text.count(OLD)}')
        return 1
    updated = text.replace(OLD, NEW)
    TARGET.write_text(updated)
    sys.stdout.write(''.join(difflib.unified_diff(
        text.splitlines(keepends=True), updated.splitlines(keepends=True),
        fromfile='a/scripts/build-nx769j-gpu.py',
        tofile='b/scripts/build-nx769j-gpu.py')))
    return 0


if __name__ == '__main__':
    sys.exit(main())
