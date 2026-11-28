#!/usr/bin/env python3
"""Stage the GPU archive for "power and bring-up only" (nx769j-gpu modes 1..9).

Two separate problems made the archive unlinkable:

1. `NativeAdrenoPool.cpp` is missing from the source list in
   `scripts/data/nx769j-adreno-inputs.json`, so `NativeAdrenoMemory.o` and
   `NativeAdrenoPublish.o` referenced NativeAdrenoPool*() with no definition.
2. The publish stack wants `iokit_physical_descriptor_close_notify`, a weak_import
   hook that needs an XNU patch this repository does not carry
   (`gpupool-device-pager-close`); a static kernel link cannot leave it undefined.

So: add the pool implementation, and leave the publish/user-client layer
(mode 10/11 in package/gpu/README.md) out of the kernel until the pager-close
patch exists.  The archive is rebuilt afterwards.

Idempotent: safe to run repeatedly.  Prints the diff.
"""

from __future__ import annotations

import difflib
import os
import subprocess
from pathlib import Path

ROOT = Path("/root/unixnu/UniXNU-NX769J")
TARGETS = (
    ROOT / "scripts/build-nx769j-gpu.py",
    Path("/root/unixnu/UniXNU/out/nx769j/ios-16.5-20F66/nx769j/tree/scripts/build-nx769j-gpu.py"),
)

OLD_WANTED = (
    "    wanted = json.loads((DEVICE / 'scripts/data/nx769j-adreno-inputs.json').read_text())"
    "['adreno740_sources']"
)
NEW_WANTED = """    # Modes 1..9 (power / GMU / ring bring-up) only.  The publish and user-client
    # layer needs XNU's gpupool-device-pager-close hook
    # (iokit_physical_descriptor_close_notify), which this board does not patch in
    # yet, and cannot survive a static kernel link without it.
    wanted = [n for n in json.loads((DEVICE / 'scripts/data/nx769j-adreno-inputs.json').read_text())['adreno740_sources']
              if n not in ('NativeAdrenoPublish.cpp', 'NativeAdrenoUserClient.cpp', 'NativeAdrenoSubmit.cpp')]
    # NativeAdrenoPool.cpp carries NativeAdrenoPoolRetain/Release/Allocate/
    # Contains/NoteView and NativeAdrenoPoolViewClosed for NativeAdrenoMemory.
    wanted.append('NativeAdrenoPool.cpp')"""

OLD_PKG = (
    "    sources += [adreno / n for n in wanted] + [PACKAGE / 'GpuPower.cpp', "
    "PACKAGE / 'GpuCommand.cpp', PACKAGE / 'GpuPublish.cpp', "
    "PACKAGE / 'GpuKernelStubs.cpp']"
)
NEW_PKG = (
    "    sources += [adreno / n for n in wanted] + [PACKAGE / 'GpuPower.cpp', "
    "PACKAGE / 'GpuCommand.cpp', PACKAGE / 'GpuKernelStubs.cpp']"
)


def patch(path: Path) -> bool:
    if not path.exists():
        print(f"skip (missing): {path}")
        return False
    before = path.read_text()
    after = before
    if NEW_WANTED in after:
        print(f"already staged: {path}")
        return False
    if OLD_WANTED not in after or OLD_PKG not in after:
        print(f"skip (anchor missing): {path}")
        return False
    after = after.replace(OLD_WANTED, NEW_WANTED).replace(OLD_PKG, NEW_PKG)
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
        env={**os.environ, "UNIXNU_XNU_ARCH": "arm64", "UNIXNU_IOS_VERSION": "16.5"},
        check=False,
    )
    print(f"build-nx769j-gpu.py exit={result.returncode}")
