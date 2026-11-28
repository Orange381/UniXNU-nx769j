#!/usr/bin/env python3
"""Let build-images.sh take extra boot-args from the environment.

The argument line is written by hand into the payload's unixnu.toml, so every new
bring-up switch (nx769j-gpu=<mode>, -v debug=0x8, ...) used to mean editing this
script.  Add one optional tail, NX_EXTRA_ARGS, so a mode can be built without
touching the stable baseline:

    NX_EXTRA_ARGS='nx769j-gpu=1 -v debug=0x8' bash porting/scripts/build-images.sh --skip-kernel

Idempotent: safe to run repeatedly.  Prints the diff.
"""

from __future__ import annotations

import difflib
from pathlib import Path

TARGET = Path("/mnt/d/9pios/porting/scripts/build-images.sh")

OLD_IMPORT = "import pathlib, re\n"
NEW_IMPORT = "import os, pathlib, re\n"

OLD_ARGS = """args = ('native-ufs-root=1 launchd_unsecure_cache=1 sheng-aks=1 '
        'sheng-data-persist=2 sheng-data-reset=1 sheng-smp=1 armcpu-spi-ipi=1 '
        'allow-root-hash-mismatch=1 ssv-seal-broken=1 native-ownfs=hfs sheng-no-lc=1 '
        'nx769j_canvas=fill')"""
NEW_ARGS = """args = ('native-ufs-root=1 launchd_unsecure_cache=1 sheng-aks=1 '
        'sheng-data-persist=2 sheng-data-reset=1 sheng-smp=1 armcpu-spi-ipi=1 '
        'allow-root-hash-mismatch=1 ssv-seal-broken=1 native-ownfs=hfs sheng-no-lc=1 '
        'nx769j_canvas=fill')
# Bring-up switches are opt-in per build so the stable baseline stays byte-identical.
args = (args + ' ' + os.environ.get('NX_EXTRA_ARGS', '')).strip()"""


def main() -> None:
    before = TARGET.read_text()
    if "NX_EXTRA_ARGS" in before:
        print("already patched")
        return
    after = before.replace(OLD_IMPORT, NEW_IMPORT).replace(OLD_ARGS, NEW_ARGS)
    if after == before:
        raise SystemExit("anchor not found")
    TARGET.write_text(after)
    print(
        "".join(
            difflib.unified_diff(
                before.splitlines(keepends=True),
                after.splitlines(keepends=True),
                fromfile="a/build-images.sh",
                tofile="b/build-images.sh",
            )
        ),
        end="",
    )


if __name__ == "__main__":
    main()
