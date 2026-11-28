#!/usr/bin/env python3
"""Compose the full 1179x2556 canvas onto the 1116x2480 panel by scaling.

iOS lays out for iPhone 14 Pro (393x852 pt at 3x = 1179x2556) because the ADT
publishes artwork-device-subtype 2556 / scale 3, and it hands the compositor
layer rectangles in that same canvas space. The panel, however, is 1116x2480.

Two mappings are wrong here:

* 1:1 (fColMap[x] = x) shows only the left 1116 of 1179 columns and the top
  2480 of 2556 rows - the right edge and bottom strip are cut off.
* the earlier "uniform scale + crop" mapping (crop 17, span 1144) kept the
  aspect ratio of the old 1125x2436 iPhone X canvas, which throws away 35
  columns of a 1179-wide one - also visibly clipped.

So map the whole canvas onto the whole panel: every canvas row and column is
sampled exactly once and nothing is clipped. The horizontal squeeze is 1179 ->
1116 (0.947) versus 2556 -> 2480 vertically (0.970), i.e. 2.4% anisotropy that
no one can see at this resolution.

Run from WSL:  python3 /mnt/d/9pios/porting/scripts/patch-compose-scale.py
"""
import difflib
import pathlib
import sys

SRC = pathlib.Path("/root/unixnu/UniXNU-NX769J/package/display/SweetFramebuffer.cpp")

IDENTITY = """			for (uint32_t x = 0; x < fWidth; x++) {
				fColMap[x] = (uint16_t)x;
			}
			for (uint32_t y = 0; y < fHeight; y++) {
				fRowMap[y] = (uint16_t)y;
			}
"""

SCALED = """			/* Map the whole canvas onto the whole panel: iOS renders all
			 * nx769j_canvas_w x nx769j_canvas_h pixels, so cropping here would
			 * cut the right edge and the bottom strip that it did draw. */
			for (uint32_t x = 0; x < fWidth; x++) {
				fColMap[x] = (uint16_t)((uint64_t)x * nx769j_canvas_w / fWidth);
			}
			for (uint32_t y = 0; y < fHeight; y++) {
				fRowMap[y] = (uint16_t)((uint64_t)y * nx769j_canvas_h / fHeight);
			}
"""


def main() -> int:
    text = SRC.read_text(encoding="utf-8")
    if "fColMap[x] = (uint16_t)((uint64_t)x * nx769j_canvas_w / fWidth)" in text:
        print("already scaled")
        return 0
    if IDENTITY not in text:
        print("identity map block not found", file=sys.stderr)
        return 1
    patched = text.replace(IDENTITY, SCALED, 1)
    SRC.write_text(patched, encoding="utf-8")
    sys.stdout.write("".join(difflib.unified_diff(
        text.splitlines(keepends=True), patched.splitlines(keepends=True),
        fromfile="a/package/display/SweetFramebuffer.cpp",
        tofile="b/package/display/SweetFramebuffer.cpp", n=4)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
