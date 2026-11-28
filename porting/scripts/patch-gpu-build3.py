#!/usr/bin/env python3
"""Resolve the UniXNU repository for the GPU build script.

`scripts/build-nx769j-gpu.py` derives the UniXNU checkout from
`<ROOT>/components.toml`, which does not exist in the device repository, so the
feed lookup ended up in the device repo and failed with
"Sm8550Platform feed missing (UniXNU out/feeds)".
"""
import difflib
import sys
from pathlib import Path

TARGET = Path('/root/unixnu/UniXNU-NX769J/scripts/build-nx769j-gpu.py')

OLD = "UNIXNU = Path(os.path.realpath(ROOT / 'components.toml')).parent\n"
NEW = """UNIXNU = Path(os.path.realpath(ROOT / 'components.toml')).parent
if not (UNIXNU / 'components.toml').exists():
    UNIXNU = ROOT.parent / 'UniXNU'
"""


def main() -> int:
    text = TARGET.read_text()
    if NEW in text:
        print('already patched')
        return 0
    if text.count(OLD) != 1:
        print(f'anchor not unique: {text.count(OLD)}')
        return 1
    updated = text.replace(OLD, NEW)
    TARGET.write_text(updated)
    sys.stdout.write(''.join(difflib.unified_diff(
        text.splitlines(keepends=True), updated.splitlines(keepends=True),
        fromfile='a/scripts/build-nx769j-gpu.py',
        tofile='b/scripts/build-nx769j-gpu.py')))
    return 0


if __name__ == '__main__':
    sys.exit(main())
