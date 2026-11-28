#!/usr/bin/env python3
"""Make scripts/build-nx769j-gpu.py runnable from the device repository.

Two problems:
  * `kernel_target` lives in the UniXNU repository's scripts/, but the script
    only puts the device repository's scripts/ on sys.path.
  * The C/C++ compile recipes live in the kernel build tree
    (out/nx769j/<profile>/nx769j/...), not in the checked-in
    build/xnu/ios-obj/... path.
"""
import difflib
import sys
from pathlib import Path

TARGET = Path('/root/unixnu/UniXNU-NX769J/scripts/build-nx769j-gpu.py')

OLD_PATH = "sys.path.insert(0, str(ROOT / 'scripts'))\n"
NEW_PATH = (
    "sys.path.insert(0, str(ROOT / 'scripts'))\n"
    "sys.path.insert(0, str(ROOT.parent / 'UniXNU/scripts'))\n"
)

OLD_RECIPE = """C_RECIPE = ROOT / 'build/xnu/ios-obj/DEVELOPMENT_ARM64_BCM2837/bsd/DEVELOPMENT/bsd_init.o.json'
CXX_RECIPE = ROOT / 'build/xnu/ios-obj/DEVELOPMENT_ARM64_BCM2837/iokit/DEVELOPMENT/IOPlatformExpert.cpo.json'
"""
NEW_RECIPE = """def _recipe(rel: str) -> Path:
    direct = ROOT / 'build/xnu/ios-obj/DEVELOPMENT_ARM64_BCM2837' / rel
    if direct.exists():
        return direct
    for hit in sorted((ROOT / 'out/nx769j').glob('*/nx769j/build/xnu/ios-obj/DEVELOPMENT_ARM64_BCM2837/' + rel)):
        return hit
    return direct


C_RECIPE = _recipe('bsd/DEVELOPMENT/bsd_init.o.json')
CXX_RECIPE = _recipe('iokit/DEVELOPMENT/IOPlatformExpert.cpo.json')
"""


def main() -> int:
    text = TARGET.read_text()
    if NEW_PATH in text and NEW_RECIPE in text:
        print('already patched')
        return 0
    updated = text
    if NEW_PATH not in updated:
        if updated.count(OLD_PATH) != 1:
            print(f'path anchor not unique: {updated.count(OLD_PATH)}')
            return 1
        updated = updated.replace(OLD_PATH, NEW_PATH)
    if NEW_RECIPE not in updated:
        if updated.count(OLD_RECIPE) != 1:
            print(f'recipe anchor not unique: {updated.count(OLD_RECIPE)}')
            return 1
        updated = updated.replace(OLD_RECIPE, NEW_RECIPE)
    TARGET.write_text(updated)
    diff = difflib.unified_diff(
        text.splitlines(keepends=True), updated.splitlines(keepends=True),
        fromfile='a/scripts/build-nx769j-gpu.py',
        tofile='b/scripts/build-nx769j-gpu.py')
    sys.stdout.write(''.join(diff))
    return 0


if __name__ == '__main__':
    sys.exit(main())
