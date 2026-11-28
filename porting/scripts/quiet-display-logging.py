#!/usr/bin/env python3
"""Quiet the display driver's periodic logging behind a boot argument.

The houji display code logs colour-source samples, copy histories and final
statistics on every window. That is useful while bringing the panel up and
useless once it works, and it scrolls the panic screen away. Route every IOLog
in the file through NX_ILOG, which only prints when the loader passed
nx769j_log=1, and read that argument once in start().
"""
from __future__ import annotations

import pathlib
import re

FRAMEBUFFER = pathlib.Path('/root/unixnu/UniXNU-NX769J/package/display/SweetFramebuffer.cpp')

HEADER = '''
/* NX769J: the houji display code logs on every sample, window and copy. Keep the
 * text in the source for bring-up, but only print it when the loader asked for it
 * (nx769j_log=1). Without the gate the log hides the panic screen and costs a
 * surprising amount of time in the copy workloop. */
static bool nx769j_log_enabled = false;
#define NX_ILOG(...) do { if (nx769j_log_enabled) { IOLog(__VA_ARGS__); } } while (0)
'''


def main() -> None:
    text = FRAMEBUFFER.read_text()
    if 'NX_ILOG' not in text:
        anchor = '#define HOUJI_LOGICAL_H nx769j_canvas_h\n'
        if anchor not in text:
            raise SystemExit('canvas macro anchor not found')
        text = text.replace(anchor, anchor + HEADER, 1)
        # Replace every IOLog call except the one inside the macro itself.
        text = re.sub(r'(?<![\w.])IOLog\(', 'NX_ILOG(', text)
        text = text.replace('#define NX_ILOG(...) do { if (nx769j_log_enabled) { NX_ILOG(__VA_ARGS__); } } while (0)',
                            '#define NX_ILOG(...) do { if (nx769j_log_enabled) { IOLog(__VA_ARGS__); } } while (0)')
        # Read the boot argument next to the canvas mode lookup.
        text = text.replace(
            '\tchar canvasMode[16] = "";\n',
            '\tchar nxLogArg[8] = "";\n'
            '\tnx769j_log_enabled = PE_parse_boot_argn("nx769j_log", nxLogArg, sizeof(nxLogArg));\n'
            '\tchar canvasMode[16] = "";\n', 1)
        FRAMEBUFFER.write_text(text)
        print('patched')
    print('NX_ILOG calls:', text.count('NX_ILOG('))
    print('raw IOLog calls:', len(re.findall(r'(?<![\w.])IOLog\(', text)))


if __name__ == '__main__':
    main()
