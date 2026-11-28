#!/usr/bin/env python3
"""Link the Adreno 750 archive into the 16.5 kernel.

`build/nx769j-gpu/libNX769JGpu.a` is produced by `scripts/build-nx769j-gpu.py`
from the pinned vendor firmware and the Linux v6.16 GMU/HFI sources.  The board
already lists every other owned archive in CONFIG_XNU_EXTRA_LD_ARCHIVES; the GPU
one was left out while the firmware was unavailable.  The probe only runs with
`nx769j-gpu=<mode>` on the command line, so linking it in is inert by default.
"""
import difflib
import sys
from pathlib import Path

TARGET = Path('/root/unixnu/UniXNU-NX769J/configs/nx769j_defconfig')
SUFFIX = ' -Wl,-force_load,{tree}/build/nx769j-gpu/libNX769JGpu.a"\n'
ANCHOR = ' -Wl,-force_load,{tree}/build/nx769j-probes/libNX769JProbes.a"\n'


def main() -> int:
    text = TARGET.read_text()
    if 'libNX769JGpu.a' in text:
        print('already patched')
        return 0
    if text.count(ANCHOR) != 1:
        print(f'anchor not unique: {text.count(ANCHOR)}')
        return 1
    updated = text.replace(ANCHOR, ANCHOR[:-2] + SUFFIX)
    TARGET.write_text(updated)
    sys.stdout.write(''.join(difflib.unified_diff(
        text.splitlines(keepends=True), updated.splitlines(keepends=True),
        fromfile='a/configs/nx769j_defconfig', tofile='b/configs/nx769j_defconfig')))
    return 0


if __name__ == '__main__':
    sys.exit(main())
