#!/usr/bin/env python3
"""Clear the fill-mode compose buffer in package/display/SweetFramebuffer.cpp.

IOMalloc does not zero its pages.  In nx769j_canvas=fill mode the panel's first
rows sample compose row 0, so any part of the logical canvas that no layer covers
showed up as a bright line across the top of the panel.  Zero the buffer once at
allocation so untouched pixels are black instead of stale kalloc memory.
"""
import difflib
import sys
from pathlib import Path

TARGET = Path('/root/unixnu/UniXNU-NX769J/package/display/SweetFramebuffer.cpp')
OLD = '\t\tfCompose = (uint32_t *)IOMalloc((vm_size_t)fComposeRowBytes * nx769j_canvas_h);\n'
NEW = OLD + (
    '\t\t/* IOMalloc does not clear. The panel\'s first rows sample compose row 0,\n'
    '\t\t * so an uncovered canvas edge showed as a bright line at the top. */\n'
    '\t\tif (fCompose != NULL) {\n'
    '\t\t\tbzero(fCompose, (size_t)fComposeRowBytes * nx769j_canvas_h);\n'
    '\t\t}\n'
)


def main() -> int:
    text = TARGET.read_text()
    if NEW in text:
        print('already patched')
        return 0
    if text.count(OLD) != 1:
        print(f'anchor not unique: {text.count(OLD)} matches')
        return 1
    updated = text.replace(OLD, NEW)
    TARGET.write_text(updated)
    diff = difflib.unified_diff(
        text.splitlines(keepends=True), updated.splitlines(keepends=True),
        fromfile='a/package/display/SweetFramebuffer.cpp',
        tofile='b/package/display/SweetFramebuffer.cpp')
    sys.stdout.write(''.join(diff))
    return 0


if __name__ == '__main__':
    sys.exit(main())
