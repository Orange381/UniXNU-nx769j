#!/usr/bin/env python3
"""Fill the 1116x2480 panel from the 1125x2436 iPhone X canvas.

The panel is 2.222 aspect; no iPhone is. Centring the iPhone X canvas leaves
22 black rows above and below (and crops 4 columns). Asking iOS for a native
1116x2480 canvas instead makes UIKit lay out for 372x826.67 points, which is
not an iPhone either and put a red band across the status bar.

`nx769j_canvas=fill` keeps the 1125x2436 logical canvas iOS believes in, blits
the layers into an owned compose buffer, then expands that buffer to the panel
with nearest-neighbour sampling using uniform scale (2480/2436) and a 14 px
horizontal crop per side. Same code path, same offsets, so a failure is one
boot argument away from the known-good centre mode.
"""
from __future__ import annotations

import pathlib
import re

SRC = pathlib.Path('/root/unixnu/UniXNU-NX769J/package/display/SweetFramebuffer.cpp')

MEMBERS_OLD = '\tint32_t       fOffX, fOffY;\n'
MEMBERS_NEW = (
    '\tint32_t       fOffX, fOffY;\n'
    '\t/* nx769j_canvas=fill: layers compose into fCompose at the logical canvas\n'
    '\t * size, then one nearest-neighbour pass expands it to the panel. */\n'
    '\tbool          fFillMode;\n'
    '\tuint32_t     *fCompose;\n'
    '\tuint32_t      fComposeRowBytes;\n'
    '\tuint16_t      fColMap[1152];\n'
    '\tuint16_t      fRowMap[2560];\n'
)

MODE_OLD = '''	char canvasMode[16] = "";
	if (PE_parse_boot_argn("nx769j_canvas", canvasMode, sizeof(canvasMode)) && !strcmp(canvasMode, "native")) {
		nx769j_canvas_w = fWidth;
		nx769j_canvas_h = fHeight;
	} else {
		nx769j_canvas_w = 1125;
		nx769j_canvas_h = 2436;
	}
'''
MODE_NEW = '''	char canvasMode[16] = "";
	if (PE_parse_boot_argn("nx769j_canvas", canvasMode, sizeof(canvasMode)) && !strcmp(canvasMode, "native")) {
		nx769j_canvas_w = fWidth;
		nx769j_canvas_h = fHeight;
	} else {
		nx769j_canvas_w = 1125;
		nx769j_canvas_h = 2436;
	}
	fFillMode = !strcmp(canvasMode, "fill") && fWidth > 0 && fHeight > 0;
'''

OFFSET_OLD = '''	fOffX = ((int32_t)nx769j_canvas_w - (int32_t)fWidth) / 2;
	fOffY = ((int32_t)nx769j_canvas_h - (int32_t)fHeight) / 2;
'''
OFFSET_NEW = '''	fOffX = ((int32_t)nx769j_canvas_w - (int32_t)fWidth) / 2;
	fOffY = ((int32_t)nx769j_canvas_h - (int32_t)fHeight) / 2;
	if (fFillMode) {
		/* Uniform scale 2480/2436 fills the panel vertically; the horizontal
		 * crop keeps circles round instead of stretching 1116 across 1117. */
		uint32_t span = (uint32_t)((uint64_t)nx769j_canvas_w * fHeight / nx769j_canvas_h);
		uint32_t crop = (nx769j_canvas_w - span) / 2;
		for (uint32_t x = 0; x < fWidth; x++) {
			fColMap[x] = (uint16_t)(crop + (uint64_t)x * span / fWidth);
		}
		for (uint32_t y = 0; y < fHeight; y++) {
			fRowMap[y] = (uint16_t)((uint64_t)y * nx769j_canvas_h / fHeight);
		}
		fComposeRowBytes = nx769j_canvas_w * 4;
		fCompose = (uint32_t *)IOMalloc((vm_size_t)fComposeRowBytes * nx769j_canvas_h);
		if (fCompose == NULL) {
			NX_ILOG("NX769J FB: no compose buffer for fill mode, centring instead\\n");
			fFillMode = false;
		}
	}
'''

PRESENT_OLD = '''	uint32_t mask = get32(rec, 0x104);
'''
PRESENT_NEW = '''	uint32_t mask = get32(rec, 0x104);
	uint32_t *dstPixels = fFillMode ? fCompose : (uint32_t *)fPixels;
	uint32_t dstRowBytes = fFillMode ? fComposeRowBytes : fRowBytes;
'''

OFFSET_APPLY_OLD = '''		dx -= fOffX;
		dy -= fOffY;
'''
OFFSET_APPLY_NEW = '''		if (!fFillMode) {
			dx -= fOffX;
			dy -= fOffY;
		}
'''

MEMCPY_OLD = '''			for(int32_t y=0;y<h;y++)
			 memcpy((void *)(fPixels+(uint64_t)(dy+y)*fRowBytes+(uint64_t)dx*4),
			  (const void *)(src+s->offset+(uint64_t)(sy+y)*s->bytesPerRow+(uint64_t)sx*4),(size_t)w*4);
'''
MEMCPY_NEW = '''			for(int32_t y=0;y<h;y++)
			 memcpy((void *)(dstPixels+(uint64_t)(dy+y)*(dstRowBytes/4)+(uint64_t)dx),
			  (const void *)(src+s->offset+(uint64_t)(sy+y)*s->bytesPerRow+(uint64_t)sx*4),(size_t)w*4);
'''

SCALE_OLD = '''	uint64_t elapsed = mach_absolute_time() - started;
'''
SCALE_NEW = '''	if (fFillMode && fCompose != NULL) {
		uint64_t scaled = mach_absolute_time();
		for (uint32_t y = 0; y < fHeight; y++) {
			const uint32_t *srow = fCompose + (uint64_t)fRowMap[y] * nx769j_canvas_w;
			uint32_t *drow = (uint32_t *)(fPixels + (uint64_t)y * fRowBytes);
			for (uint32_t x = 0; x < fWidth; x++) {
				drow[x] = srow[fColMap[x]];
			}
		}
		__atomic_add_fetch(&houji_fb_scale_ticks, mach_absolute_time() - scaled, __ATOMIC_RELAXED);
	}
	uint64_t elapsed = mach_absolute_time() - started;
'''

COUNTER_OLD = 'static uint64_t houji_fb_copy_bytes, houji_fb_present_ticks, houji_fb_max_present_ticks;\n'
COUNTER_NEW = ('static uint64_t houji_fb_copy_bytes, houji_fb_present_ticks, houji_fb_max_present_ticks;\n'
               'static uint64_t houji_fb_scale_ticks;\n')


def replace_once(text: str, old: str, new: str, what: str) -> str:
    if new in text:
        return text
    count = text.count(old)
    if count != 1:
        raise SystemExit(f'{what}: expected 1 match, found {count}')
    return text.replace(old, new, 1)


def main() -> None:
    text = SRC.read_text()
    if 'fFillMode' in text:
        print('already patched')
        return
    text = replace_once(text, COUNTER_OLD, COUNTER_NEW, 'scale counter')
    text = replace_once(text, MEMBERS_OLD, MEMBERS_NEW, 'class members')
    text = replace_once(text, MODE_OLD, MODE_NEW, 'canvas mode')
    text = replace_once(text, OFFSET_OLD, OFFSET_NEW, 'offsets')
    text = replace_once(text, PRESENT_OLD, PRESENT_NEW, 'present target')
    text = replace_once(text, OFFSET_APPLY_OLD, OFFSET_APPLY_NEW, 'offset apply')
    text = replace_once(text, MEMCPY_OLD, MEMCPY_NEW, 'blit')
    text = replace_once(text, SCALE_OLD, SCALE_NEW, 'scale pass')
    SRC.write_text(text)
    print('patched')


if __name__ == '__main__':
    main()
