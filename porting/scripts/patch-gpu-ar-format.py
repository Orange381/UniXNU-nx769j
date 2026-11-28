#!/usr/bin/env python3
"""Make the GPU archive Darwin-format so ld64 accepts it.

The GPU archive is produced with `xcrun ar rcs`, which on this Linux toolchain
ends up as a GNU archive (a `//` long-name table after `!<arch>`).  Apple's
ld64 refuses those outright:

    ld: warning: ignoring file .../libNX769JGpu.a, building for iOS-arm64 but
    attempting to link with file built for unknown-unsupported file format
    ( 0x21 0x3C 0x61 0x72 0x63 0x68 0x3E 0x0A 0x2F 0x2F ...)

Every other kernel archive on this board (display, probes, ...) is BSD format
with `#1/<len>` extended names, which ld64 does read.  Build the GPU archive
the same way with `llvm-ar --format=darwin`.

Idempotent: safe to run repeatedly.  Prints the resulting diff.
"""

from __future__ import annotations

import difflib
import subprocess
from pathlib import Path

ROOT = Path("/root/unixnu/UniXNU-NX769J")
TARGETS = (
    ROOT / "scripts/build-nx769j-gpu.py",
    Path("/root/unixnu/UniXNU/out/nx769j/ios-16.5-20F66/nx769j/tree/scripts/build-nx769j-gpu.py"),
)

OLD = "    subprocess.run(['xcrun', 'ar', 'rcs', archive, *objects], check=True)"
NEW = """    # ld64 only reads BSD/Darwin archives; a GNU `ar` archive (the `//`
    # long-name table) is rejected as "unknown-unsupported file format".
    subprocess.run(['llvm-ar', '--format=darwin', 'rcs', str(archive), *objects], check=True)"""


def patch(path: Path) -> bool:
    if not path.exists():
        print(f"skip (missing): {path}")
        return False
    before = path.read_text()
    if NEW in before:
        print(f"already patched: {path}")
        return False
    if OLD not in before:
        print(f"skip (anchor missing): {path}")
        return False
    after = before.replace(OLD, NEW)
    path.write_text(after)
    diff = difflib.unified_diff(
        before.splitlines(keepends=True),
        after.splitlines(keepends=True),
        fromfile=f"a/{path.name}",
        tofile=f"b/{path.name}",
    )
    print("".join(diff), end="")
    return True


changed = False
for target in TARGETS:
    changed |= patch(target)

if changed:
    print("\nre-running the GPU archive build")
    result = subprocess.run(
        ["python3", "scripts/build-nx769j-gpu.py"],
        cwd=ROOT,
        env={
            **__import__("os").environ,
            "UNIXNU_XNU_ARCH": "arm64",
            "UNIXNU_IOS_VERSION": "16.5",
        },
        check=False,
    )
    print(f"build-nx769j-gpu.py exit={result.returncode}")
