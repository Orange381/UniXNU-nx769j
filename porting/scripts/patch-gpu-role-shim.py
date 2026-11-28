#!/usr/bin/env python3
"""Complete the iOS 16 GPU-role shim: define PRIO_DARWIN_GPU_DENY as well.

`NativeAdrenoUserClient.cpp` compares the task's GPU role against
PRIO_DARWIN_GPU_DENY, PRIO_DARWIN_GPU_BACKGROUND and PRIO_DARWIN_GPU_UTILITY.
The iOS 16 shim only defined the last two, so the build failed with
`error: use of undeclared identifier 'PRIO_DARWIN_GPU_DENY'`.

The shim reports role 0 for every task, so DENY only has to be a value that no
task can report; (-1) keeps it out of the range the shim can return.
"""
import difflib
import sys
from pathlib import Path

TARGET = Path('/root/unixnu/UniXNU-NX769J/patches/drivers/Adreno740/ios16-no-gpu-role.patch')
OLD = "+#define PRIO_DARWIN_GPU_BACKGROUND (-2)\n"
NEW = (OLD
       + "+/* No task reports DENY on iOS 16 (the shim returns role 0), but the submission path compares against it. */\n"
       + "+#define PRIO_DARWIN_GPU_DENY (-1)\n")
OLD_HEADER = "@@ -1,7 +1,11 @@\n"
NEW_HEADER = "@@ -1,7 +1,13 @@\n"


def main() -> int:
    text = TARGET.read_text()
    if 'PRIO_DARWIN_GPU_DENY' in text:
        print('already patched')
        return 0
    if text.count(OLD) != 1 or text.count(OLD_HEADER) != 1:
        print(f'anchor not unique: {text.count(OLD)} / {text.count(OLD_HEADER)}')
        return 1
    updated = text.replace(OLD, NEW).replace(OLD_HEADER, NEW_HEADER)
    TARGET.write_text(updated)
    sys.stdout.write(''.join(difflib.unified_diff(
        text.splitlines(keepends=True), updated.splitlines(keepends=True),
        fromfile='a/patches/drivers/Adreno740/ios16-no-gpu-role.patch',
        tofile='b/patches/drivers/Adreno740/ios16-no-gpu-role.patch')))
    return 0


if __name__ == '__main__':
    sys.exit(main())
