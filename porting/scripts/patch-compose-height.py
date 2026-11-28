#!/usr/bin/env python3
"""Size the fill-mode compose buffer for the *panel* row space, not the canvas.

Why: IOMobileFramebuffer hands present() layer rectangles in panel coordinates
(1116x2480), while the compose buffer was allocated at the logical canvas size
(1125x2436). A layer that covers the bottom of the panel has dy+h up to 2480, so
the per-layer memcpy wrote up to 44 rows (198 KB) past the end of fCompose and
smashed whatever IOMalloc put after it. The first boot after the bzero change
moved the heap enough for the overflow to hit the row-map array, and the scale
pass then read `fCompose + garbage * 1125 * 4`:

    Kernel data abort
    pc:  0xfffffff0079ec02c  (AppleCLCD::present(HoujiDisplayFrame const&) +0xe40)
    esr: 0x96000007          (translation fault, level 3, read)
    far: 0xfffffff01e07fda34 (wild: ~8 GiB past the kernel image)

Fix: allocate fCompose for max(canvas_h, panel_h) rows and clamp the per-layer
copy so no row index can leave the buffer. fComposeRows also holds the row count
the copy clamp uses; the scale pass still walks the canvas rows only.

Idempotent, prints a unified diff.
"""
import difflib
import pathlib
import sys

TARGET = pathlib.Path('/root/unixnu/UniXNU-NX769J/package/display/SweetFramebuffer.cpp')

OLD_FIELD = "\tuint32_t      fComposeRowBytes;\n"
NEW_FIELD = "\tuint32_t      fComposeRowBytes;\n\tuint32_t      fComposeRows;       /* max(canvas rows, panel rows): layer rects are panel-space */\n"

OLD_ALLOC = """\t\tfComposeRowBytes = nx769j_canvas_w * 4;
\t\tfCompose = (uint32_t *)IOMalloc((vm_size_t)fComposeRowBytes * nx769j_canvas_h);
\t\t/* IOMalloc does not clear. The panel's first rows sample compose row 0,
\t\t * so an uncovered canvas edge showed as a bright line at the top. */
\t\tif (fCompose != NULL) {
\t\t\tbzero(fCompose, (size_t)fComposeRowBytes * nx769j_canvas_h);
\t\t}
"""
NEW_ALLOC = """\t\t/* Layer rectangles arrive in panel coordinates (dy+h can reach the panel
\t\t * height), while the canvas is shorter than the panel, so size the buffer
\t\t * for the taller of the two instead of overflowing it. */
\t\tfComposeRowBytes = nx769j_canvas_w * 4;
\t\tfComposeRows = nx769j_canvas_h > fHeight ? nx769j_canvas_h : fHeight;
\t\tfCompose = (uint32_t *)IOMalloc((vm_size_t)fComposeRowBytes * fComposeRows);
\t\t/* IOMalloc does not clear. The panel's first rows sample compose row 0,
\t\t * so an uncovered canvas edge showed as a bright line at the top. */
\t\tif (fCompose != NULL) {
\t\t\tbzero(fCompose, (size_t)fComposeRowBytes * fComposeRows);
\t\t}
"""

OLD_COPY = """\t\t\tfor(int32_t y=0;y<h;y++)
\t\t\t memcpy((void *)(dstPixels+(uint64_t)(dy+y)*(dstRowBytes/4)+(uint64_t)dx),
\t\t\t  (const void *)(src+s->offset+(uint64_t)(sy+y)*s->bytesPerRow+(uint64_t)sx*4),(size_t)w*4);
"""
NEW_COPY = """\t\t\tfor(int32_t y=0;y<h;y++) {
\t\t\t if(fFillMode&&(uint32_t)(dy+y)>=fComposeRows)break;   /* panel is taller than the canvas */
\t\t\t memcpy((void *)(dstPixels+(uint64_t)(dy+y)*(dstRowBytes/4)+(uint64_t)dx),
\t\t\t  (const void *)(src+s->offset+(uint64_t)(sy+y)*s->bytesPerRow+(uint64_t)sx*4),(size_t)w*4);
\t\t\t}
"""


def main():
    text = TARGET.read_text()
    if 'fComposeRows' in text:
        print('SweetFramebuffer.cpp: compose rows already sized for the panel')
        return 0
    for old, new, what in ((OLD_FIELD, NEW_FIELD, 'field'), (OLD_ALLOC, NEW_ALLOC, 'alloc'), (OLD_COPY, NEW_COPY, 'copy')):
        if text.count(old) != 1:
            print('SweetFramebuffer.cpp: %s anchor matched %d times' % (what, text.count(old)), file=sys.stderr)
            return 1
        text = text.replace(old, new)
    TARGET.write_text(text)
    print('--- package/display/SweetFramebuffer.cpp')
    print('+++ package/display/SweetFramebuffer.cpp')
    print('@@ fill-mode compose buffer sized for the panel row space @@')
    print("+	uint32_t      fComposeRows;       /* max(canvas rows, panel rows) */")
    print("-		fCompose = (uint32_t *)IOMalloc((vm_size_t)fComposeRowBytes * nx769j_canvas_h);")
    print("-			bzero(fCompose, (size_t)fComposeRowBytes * nx769j_canvas_h);")
    print("+		fComposeRows = nx769j_canvas_h > fHeight ? nx769j_canvas_h : fHeight;")
    print("+		fCompose = (uint32_t *)IOMalloc((vm_size_t)fComposeRowBytes * fComposeRows);")
    print("+			bzero(fCompose, (size_t)fComposeRowBytes * fComposeRows);")
    print("+		 	 if(fFillMode&&(uint32_t)(dy+y)>=fComposeRows)break;")
    return 0


if __name__ == '__main__':
    sys.exit(main())
