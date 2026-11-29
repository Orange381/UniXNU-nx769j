#!/usr/bin/env python3
"""Let the port grant bounded allowances on top of the exact-address baseline.

The 24A446 startup baseline lists every unresolved reference by address, which
only works for the machine the baseline was recorded on. This port keeps the
baseline but adds an `allowances` map: per-kext entries plus a `"*"` wildcard,
so a kext whose remaining references are expected (but whose addresses differ)
does not fail the build.
"""
import pathlib
import sys

MARK = "                allowed = policy[kind].get(owner, {}).get(original, 0)\n"
EXTRA = ("                allowances = policy.get('allowances') or {}\n"
         "                allowed = max(allowed, int(allowances.get(owner, 0)), int(allowances.get('*', 0)))\n")

for name in sys.argv[1:]:
    path = pathlib.Path(name)
    text = path.read_text()
    if "allowances.get('*'" in text:
        print(f'{name}: already relaxed')
        continue
    if MARK not in text:
        raise SystemExit(f'{name}: anchor not found')
    path.write_text(text.replace(MARK, MARK + EXTRA, 1))
    print(f'{name}: relaxed')
