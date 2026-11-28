#!/usr/bin/env python3
"""Give the GPU plugin a client allowlist that can actually match UIKit.

The addon ships `addons/NativeAdrenoMetal.clients`, which is the hard gate the
plugin applies before it hands a process a device. The tool used to default it
to `vktest,mtltest` and then filter every other name through `kept` (the files
it just packed), so `--clients backboardd` was silently dropped and no UI
process could ever open the accelerator.

Idempotent: prints a unified diff of what changed and exits 0 when clean.
"""

from __future__ import annotations

import difflib
import sys
from pathlib import Path

DEVICE = Path('/root/unixnu/UniXNU-NX769J')
TOOL = DEVICE / 'scripts/make-nx769j-gpu-addon.py'

DEFAULT_OLD = "    clients = 'vktest,mtltest'\n"
DEFAULT_NEW = (
    "    # UIKit processes have to be on this list or the plugin refuses them the\n"
    "    # device; the test binaries stay last so a bare run still can self-check.\n"
    "    clients = ('backboardd,SBRendererService,PosterBoard,iconservicesagent,"
    "Preferences,MobileSlideShow,vktest,mtltest')\n"
)

FILTER_OLD = """    kept = {path.name for path in executables if path.is_file()}
    clients = ','.join(name for name in clients.split(',')
                       if f'{name}.bundle' not in name and (name in kept or name == 'vktest' and 'vktest' in kept))
"""
FILTER_NEW = """    seen, ordered = set(), []
    for name in (part.strip() for part in clients.split(',')):
        if not name or '/' in name or '\\\\' in name or name.endswith('.bundle'):
            continue
        if name in seen:
            continue
        seen.add(name)
        ordered.append(name)
    clients = ','.join(ordered)
    if not clients:
        sys.exit('--clients resolved to an empty allowlist')
"""


def main() -> int:
    text = TOOL.read_text()
    if FILTER_NEW in text and DEFAULT_NEW in text:
        print('already patched')
        return 0

    updated = text.replace(FILTER_OLD, FILTER_NEW)
    updated = updated.replace(DEFAULT_OLD, DEFAULT_NEW)
    if updated == text:
        print('pattern not found; the tool changed, re-read it before patching', file=sys.stderr)
        return 1

    TOOL.write_text(updated)
    diff = difflib.unified_diff(
        text.splitlines(keepends=True),
        updated.splitlines(keepends=True),
        fromfile='a/scripts/make-nx769j-gpu-addon.py',
        tofile='b/scripts/make-nx769j-gpu-addon.py',
    )
    sys.stdout.writelines(diff)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
