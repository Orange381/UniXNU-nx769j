#!/usr/bin/env python3
"""Stop clipping compose-buffer layers to the panel size.

In fill mode `present()` composes every layer into `fCompose`, which is
nx769j_canvas_w x fComposeRows (1179x2556 on this board). The clip that runs
just before the memcpy is written against `fWidth`/`fHeight` - the *panel*
geometry (1116x2480) - so every row and column of the canvas beyond the panel
was dropped on the floor. That is what showed up on screen as "cropped" content
with a 1:1 map and as black bars with the scaled map: the canvas really was
never painted there.

Clip against the destination instead: panel size when copying straight to the
scanout, canvas size when composing.

Run from WSL:  python3 /mnt/d/9pios/porting/scripts/patch-display-clip.py
"""
import difflib
import pathlib
import sys

SRC = pathlib.Path("/root/unixnu/UniXNU-NX769J/package/display/SweetFramebuffer.cpp")

OLD = """		if (w > (int32_t)fWidth - dx) {
			w = (int32_t)fWidth - dx;
		}
		if (h > (int32_t)fHeight - dy) {
			h = (int32_t)fHeight - dy;
		}
"""

NEW = """		/* Clip to the destination: the panel when copying straight to scanout,
		 * the compose canvas when fill mode is composing at logical size. */
		{
			int32_t clipW = fFillMode ? (int32_t)nx769j_canvas_w : (int32_t)fWidth;
			int32_t clipH = fFillMode ? (int32_t)fComposeRows : (int32_t)fHeight;
			if (w > clipW - dx) {
				w = clipW - dx;
			}
			if (h > clipH - dy) {
				h = clipH - dy;
			}
		}
"""


def main() -> int:
    text = SRC.read_text(encoding="utf-8")
    if "clipW = fFillMode ?" in text:
        print("already clipped to destination")
        return 0
    if OLD not in text:
        print("clip block not found", file=sys.stderr)
        return 1
    patched = text.replace(OLD, NEW, 1)
    SRC.write_text(patched, encoding="utf-8")
    sys.stdout.write("".join(difflib.unified_diff(
        text.splitlines(keepends=True), patched.splitlines(keepends=True),
        fromfile="a/package/display/SweetFramebuffer.cpp",
        tofile="b/package/display/SweetFramebuffer.cpp", n=3)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
