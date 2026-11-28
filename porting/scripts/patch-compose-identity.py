#!/usr/bin/env python3
"""Map compose pixels 1:1 onto the panel in fill mode.

The layer rectangles handed to AppleCLCD::present() are already in panel
coordinates: IOMobileFramebuffer scaled the logical canvas (1179x2556 for the
D73AP identity) down onto the 1116x2480 panel before calling present(). Sampling
the canvas with a scale factor therefore also samples the canvas rows/columns
that no layer ever wrote - they stay zero after the bzero() - and those zeros
came out as a black band along the right and bottom edges of the screen.

Identity maps keep the logical canvas (so UIKit still lays out the 14 Pro status
bar and the Dynamic Island) while the composite itself is a 1:1 panel image.

Run from WSL:  python3 /mnt/d/9pios/porting/scripts/patch-compose-identity.py
"""
import difflib
import pathlib
import sys

SRC = pathlib.Path("/root/unixnu/UniXNU-NX769J/package/display/SweetFramebuffer.cpp")

SCALE_BLOCK = '''		uint32_t span = (uint32_t)((uint64_t)nx769j_canvas_w * fHeight / nx769j_canvas_h);
		uint32_t crop = (nx769j_canvas_w - span) / 2;
'''

IDENTITY_BLOCK = '''		/* The layer rectangles are already panel coordinates: IOMobileFramebuffer
		 * scaled the logical canvas onto the 1116x2480 panel before present().
		 * Sampling the canvas with a scale factor therefore reads canvas rows and
		 * columns no layer ever wrote; they stay black and showed up as a band
		 * along the right and bottom edge. One panel pixel, one compose pixel. */
'''

MAP_LOOPS = '''			for (uint32_t x = 0; x < fWidth; x++) {
				fColMap[x] = (uint16_t)(crop + (uint64_t)x * span / fWidth);
			}
			for (uint32_t y = 0; y < fHeight; y++) {
				fRowMap[y] = (uint16_t)((uint64_t)y * nx769j_canvas_h / fHeight);
			}
'''

IDENTITY_LOOPS = '''			for (uint32_t x = 0; x < fWidth; x++) {
				fColMap[x] = (uint16_t)x;
			}
			for (uint32_t y = 0; y < fHeight; y++) {
				fRowMap[y] = (uint16_t)y;
			}
'''


def main() -> int:
    text = SRC.read_text(encoding="utf-8")
    if IDENTITY_LOOPS in text:
        print("already identity-mapped")
        return 0
    if SCALE_BLOCK not in text:
        print("pattern not found: scale block", file=sys.stderr)
        return 1
    if MAP_LOOPS not in text:
        print("pattern not found: map loops", file=sys.stderr)
        return 1

    patched = text.replace(SCALE_BLOCK, IDENTITY_BLOCK, 1)
    patched = patched.replace(MAP_LOOPS, IDENTITY_LOOPS, 1)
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
