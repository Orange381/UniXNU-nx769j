#!/usr/bin/env python3
"""Take libNX769JGpu.a back off the kernel link line.

Why: the archive is a *host* GPU bring-up library with global C++ constructors
(`__GLOBAL__sub_I_NativeAdrenoPublish.cpp` in NativeAdrenoPublish.o). Linking it
with `-Wl,-force_load` pulls every object in, so those constructors run during
kernel early-init on a board whose GPU is not powered yet. The first boot with it
linked panicked inside the display present path:

    Kernel data abort
    pc:  0xfffffff0079ec02c   (AppleCLCD::present(HoujiDisplayFrame const&) +0xe40)
    esr: 0x96000007           (same-EL data abort, translation fault L3, read)
    far: 0xfffffff01e07fda34  (wild: ~8 GiB past the kernel image)

The library itself still builds (scripts/build-nx769j-gpu.py) and stays in
build/nx769j-gpu/; it is only *linked* again once GPU bring-up starts from a
boot-arg gated path instead of from static initialisers.

Idempotent: prints the resulting CONFIG_XNU_EXTRA_LD_ARCHIVES line.
"""
import pathlib
import re
import sys

DEFCONFIG = pathlib.Path('/root/unixnu/UniXNU-NX769J/configs/nx769j_defconfig')


def main():
    text = DEFCONFIG.read_text()
    pattern = re.compile(r'^(CONFIG_XNU_EXTRA_LD_ARCHIVES=)"(.*)"\s*$', re.M)
    match = pattern.search(text)
    if not match:
        print('nx769j_defconfig: CONFIG_XNU_EXTRA_LD_ARCHIVES not found', file=sys.stderr)
        return 1
    value = match.group(2)
    stripped = re.sub(r'\s*-Wl,-force_load,\S*libNX769JGpu\.a', '', value).rstrip()
    if stripped == value:
        print('nx769j_defconfig: GPU archive already absent from the link line')
        print('CONFIG_XNU_EXTRA_LD_ARCHIVES="%s"' % value)
        return 0
    new_line = match.group(1) + '"' + stripped + '"'
    updated = text[:match.start()] + new_line + text[match.end():]
    DEFCONFIG.write_text(updated)
    print('--- configs/nx769j_defconfig')
    print('+++ configs/nx769j_defconfig')
    print('@@ CONFIG_XNU_EXTRA_LD_ARCHIVES @@')
    print('-CONFIG_XNU_EXTRA_LD_ARCHIVES="%s"' % value)
    print('+CONFIG_XNU_EXTRA_LD_ARCHIVES="%s"' % stripped)
    return 0


if __name__ == '__main__':
    sys.exit(main())
