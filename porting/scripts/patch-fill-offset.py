#!/usr/bin/env python3
"""Do not centre-shift layer rectangles in fill mode.

present() subtracts fOffX/fOffY from every layer rectangle. That offset exists
to centre a canvas that is SMALLER than the panel. In fill mode the canvas is
1179x2556, larger than the 1116x2480 panel, and IOMobileFramebuffer has already
scaled the logical canvas onto the panel, so the rectangles arrive in panel
coordinates: subtracting 31 columns and 38 rows moved the whole composite up and
to the left and left the right column band and the bottom row band unpainted -
the black edges on screen.

Run from WSL:  python3 /mnt/d/9pios/porting/scripts/patch-fill-offset.py
"""
import difflib
import pathlib
import sys

SRC = pathlib.Path("/root/unixnu/UniXNU-NX769J/package/display/SweetFramebuffer.cpp")

OLD = '''	fOffX = ((int32_t)nx769j_canvas_w - (int32_t)fWidth) / 2;
	fOffY = ((int32_t)nx769j_canvas_h - (int32_t)fHeight) / 2;
'''

NEW = '''	/* Only centre when the canvas is smaller than the panel. In fill mode the
	 * layer rectangles already are panel coordinates (IOMobileFramebuffer scaled
	 * the logical canvas onto the panel first), so a positive offset here moves
	 * the composite up and left and leaves the right and bottom edges unpainted. */
	fOffX = fFillMode ? 0 : ((int32_t)nx769j_canvas_w - (int32_t)fWidth) / 2;
	fOffY = fFillMode ? 0 : ((int32_t)nx769j_canvas_h - (int32_t)fHeight) / 2;
'''


def main() -> int:
    text = SRC.read_text(encoding="utf-8")
    if "fOffX = fFillMode ? 0" in text:
        print("already unshifted in fill mode")
        return 0
    if OLD not in text:
        print("pattern not found: offset block", file=sys.stderr)
        return 1
    patched = text.replace(OLD, NEW, 1)
    SRC.write_text(patched, encoding="utf-8")
    diff = difflib.unified_diff(
        text.splitlines(keepends=True),
        patched.splitlines(keepends=True),
        fromfile="a/package/display/SweetFramebuffer.cpp",
        tofile="b/package/display/SweetFramebuffer.cpp",
        n=4,
    )
    sys.stdout.write("".join(diff))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
