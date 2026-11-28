#!/usr/bin/env python3
"""Give the GPU compile an explicit kernel target.

The CommandLineTools clang++ driver defaults to `arm64e-apple-macos26.0`, while
the kernel recipes carry `-miphoneos-version-min=17.0`.  With `-Werror` in the
flag list that combination is fatal, and without an explicit `-target` the objects
would be tagged arm64e/macOS and fail the kernel object audit.  Pin the target to
the kernel triple (arm64-apple-ios16.5 for the 16.5 tree) and silence the
overriding warning.
"""
import difflib
import sys
from pathlib import Path

TARGET = Path('/root/unixnu/UniXNU-NX769J/scripts/build-nx769j-gpu.py')

OLD = "    flags = ['-Wall', '-Werror', *quiet, '-I', str(ROOT / '.cache/xnu-work/osfmk')]\n"
NEW = ("    flags = ['-Wall', '-Werror', *quiet, '-Wno-overriding-option', '-target', TRIPLE,\n"
       "             '-I', str(ROOT / '.cache/xnu-work/osfmk')]\n")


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
