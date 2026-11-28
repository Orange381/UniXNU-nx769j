#!/usr/bin/env python3
"""Link the Adreno 750 bring-up archive into the kernel.

The archive is inert without the boot-arg `nx769j-gpu=<mode>` (GpuPower.cpp
parses it, default 0, and `nx769j_gpu_start()` returns immediately), so simply
force-loading it is safe: `patches/xnu/nx769j-probes.patch` already calls
`nx769j_gpu_start()` from the probe thread, and `package/cpu/PlatformHooks.cpp`
provides weak stubs for the link.

Run from WSL:  python3 /mnt/d/9pios/porting/scripts/link-gpu-archive.py
"""
import difflib
import pathlib
import sys

DEFCONFIG = pathlib.Path("/root/unixnu/UniXNU-NX769J/configs/nx769j_defconfig")
FLAG = " -Wl,-force_load,{tree}/build/nx769j-gpu/libNX769JGpu.a"


def main() -> int:
    text = DEFCONFIG.read_text(encoding="utf-8")
    if FLAG in text:
        print("gpu archive already linked")
        return 0
    out = []
    hit = False
    for line in text.splitlines(keepends=True):
        if line.startswith("CONFIG_XNU_EXTRA_LD_ARCHIVES=") and not hit:
            hit = True
            line = line.rstrip("\n")
            assert line.endswith('"'), line
            line = line[:-1] + FLAG + '"\n'
        out.append(line)
    if not hit:
        print("CONFIG_XNU_EXTRA_LD_ARCHIVES not found", file=sys.stderr)
        return 1
    patched = "".join(out)
    DEFCONFIG.write_text(patched, encoding="utf-8")
    sys.stdout.write("".join(difflib.unified_diff(
        text.splitlines(keepends=True), patched.splitlines(keepends=True),
        fromfile="a/configs/nx769j_defconfig", tofile="b/configs/nx769j_defconfig", n=1)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
