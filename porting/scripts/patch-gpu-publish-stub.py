#!/usr/bin/env python3
"""Answer GpuPower.cpp's publish hooks while the publish layer is not linked.

`GpuPower.cpp` still calls the mode-11 stage announcements:

    stage(nx769j_gpu::publish() ? 0xfc : 0xfb);   /* GpuPower.cpp:484 */
    nx769j_gpu::publishReport();                  /* GpuPower.cpp:553 */

Those live in `package/gpu/GpuPublish.cpp`, which pulls the NativeAdrenoPublish /
user-client stack — not linkable until XNU carries the
`gpupool-device-pager-close` hook (`iokit_physical_descriptor_close_notify`).

Append weak definitions to `package/gpu/GpuKernelStubs.cpp` (the file that already
answers the rest of the Adreno740 board hooks).  Weak so the real implementations
take over once the publish layer is linked again.

Idempotent: safe to run repeatedly.  Prints the diff.
"""

from __future__ import annotations

import difflib
from pathlib import Path

TARGETS = (
    Path("/root/unixnu/UniXNU-NX769J/package/gpu/GpuKernelStubs.cpp"),
    Path("/root/unixnu/UniXNU/out/nx769j/ios-16.5-20F66/nx769j/tree/package/gpu/GpuKernelStubs.cpp"),
)

MARKER = "namespace nx769j_gpu {"
BLOCK = """
// GpuPower.cpp announces the publish stage (nx769j-gpu=10/11) but GpuPublish.cpp is
// not linked while this board lacks XNU's gpupool-device-pager-close hook
// (iokit_physical_descriptor_close_notify, a weak_import the static kernel link
// cannot leave unresolved). Weak: the real layer wins when it comes back.
namespace nx769j_gpu {
__attribute__((weak)) bool
publish()
{
	return false;
}

__attribute__((weak)) void
publishReport()
{
}
}
"""


def patch(path: Path) -> bool:
    if not path.exists():
        print(f"skip (missing): {path}")
        return False
    before = path.read_text()
    if MARKER in before:
        print(f"already stubbed: {path}")
        return False
    after = before.rstrip("\n") + "\n" + BLOCK
    path.write_text(after)
    diff = difflib.unified_diff(
        before.splitlines(keepends=True),
        after.splitlines(keepends=True),
        fromfile=f"a/{path.name}",
        tofile=f"b/{path.name}",
    )
    print("".join(diff), end="")
    return True


for target in TARGETS:
    patch(target)
