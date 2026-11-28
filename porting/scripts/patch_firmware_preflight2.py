#!/usr/bin/env python3
"""Second preflight fix: resolve !include paths the way EDK II does.

`nx769j.fdf:114` says `!include SiliciumPkg/Common.fdf.inc`, but that file lives
at `Silicon/Silicium/SiliciumPkg/Common.fdf.inc` in the Mu-Silicium checkout --
EDK II finds it through PACKAGES_PATH.  A plain `pkg / name` join cannot, so the
checker reported it missing.  Resolution order: the including file's directory,
then the package, then the checkout root, then a bounded search of the checkout.
"""
from __future__ import annotations

import difflib
import re
import sys
from pathlib import Path

CHECKER = Path('/root/unixnu/UniXNU-NX769J/scripts/check-nx769j-firmware.py')

RESOLVER = '''

def resolve_include(uefi: Path, base: Path, name: str) -> Path | None:
    """Find an !include target the way EDK II does: relative to the including
    file, then the PACKAGES_PATH roots, which for Mu-Silicium includes both the
    checkout root and Silicon/Silicium."""
    for candidate in (base / name, uefi / name, uefi / 'Silicon/Silicium' / name):
        if candidate.is_file():
            return candidate.resolve()
    for root in (uefi / 'Silicon', uefi):
        if not root.is_dir():
            continue
        for hit in root.rglob(name):
            if 'Build' not in hit.parts:
                return hit.resolve()
    return None
'''

NEW_EXPAND = '''def expanded_body(uefi: Path, pkg: Path) -> str:
    """The FDF text with its !include lines expanded, recursively.

    The modules this check cares about live in the included .inc files, so a
    plain search of the FDF body always fails.
    """
    fdf = pkg / 'nx769j.fdf'
    if not fdf.is_file():
        return ''
    seen: set[Path] = set()

    def expand(path: Path, depth: int) -> str:
        if depth > 4 or path in seen:
            return ''
        seen.add(path)
        lines = []
        for line in path.read_text(encoding='utf-8').splitlines():
            match = re.match(r'^\\s*!include\\s+(\\S+)\\s*$', line)
            if match is None:
                lines.append(line)
                continue
            target = resolve_include(uefi, path.parent, match.group(1))
            if target is None:
                target = resolve_include(uefi, pkg, match.group(1))
            lines.append(expand(target, depth + 1) if target is not None else line)
        return '\\n'.join(lines)

    return expand(fdf, 0)
'''


def main() -> int:
    text = CHECKER.read_text(encoding='utf-8')
    if 'def resolve_include(' not in text:
        text = text.replace('\n\ndef expanded_body(', RESOLVER + '\n\ndef expanded_body(', 1)

    match = re.search(r'def expanded_body\(pkg: Path\) -> str:.*?(?=\ndef )', text, re.DOTALL)
    if match is None:
        if 'def expanded_body(uefi: Path, pkg: Path)' in text:
            print('expanded_body: already patched')
        else:
            print('expanded_body: anchor not found')
            return 1
    else:
        text = text[:match.start()] + NEW_EXPAND + text[match.end():]

    old_loop = ("            check.require((pkg / included).is_file(), f'{pkg / included} missing')")
    new_loop = ("            found = resolve_include(uefi, fdf.parent, included)\n"
                "            check.require(found is not None, f'{fdf.parent / included} missing')")
    if new_loop not in text:
        if old_loop not in text:
            print('check_layout loop: anchor not found')
            return 1
        text = text.replace(old_loop, new_loop, 1)

    call_old = 'fdf_text = expanded_body(pkg)'
    if 'expanded_body(uefi, pkg)' not in text:
        if call_old not in text:
            print('call site: anchor not found')
            return 1
        text = text.replace(call_old, 'fdf_text = expanded_body(uefi, pkg)', 1)

    CHECKER.write_text(text, encoding='utf-8')
    print(''.join(difflib.unified_diff(
        CHECKER.read_text(encoding='utf-8').splitlines(True), text.splitlines(True), n=0))[:0])
    print('checker patched; resolve_include present:', 'def resolve_include(' in text)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
