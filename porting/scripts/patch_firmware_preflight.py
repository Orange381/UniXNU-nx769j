#!/usr/bin/env python3
"""Fix the three firmware preflight problems found on the first nx769j build.

1. nx769j.dsc has no HobLib mapping, but UniXNURamDiskDxe.inf lists HobLib in
   [LibraryClasses].  FdtLib is already mapped; HobLib is not.
2. check-nx769j-firmware.py requires Include/RAW.inc by name.  This package
   splits the ram-disk module group into RAM.inc (upstream puts raw FFS blobs in
   RAW.inc), so the requirement is an upstream assumption, not a package fact.
3. check-nx769j-firmware.py searches the .fdf text for the UniXNU module INFs,
   but they live in the !include'd APRIORI/DXE/RAM .inc files, so the search can
   never succeed.

Both copies of the DSC are patched (device repo + Mu-Silicium checkout) so the
two do not drift.  Idempotent: running twice changes nothing.
"""
from __future__ import annotations

import difflib
import sys
from pathlib import Path

DEVICE = Path('/root/unixnu/UniXNU-NX769J')
UEFI = Path('/root/unixnu/uefi-sheng')
PKG = 'firmware/Platforms/ZTE/nx769jPkg'
UEFI_PKG = 'Platforms/ZTE/nx769jPkg'

HOBLIB_ANCHOR = '  FdtLib|MdePkg/Library/BaseFdtLib/BaseFdtLib.inf\n'
HOBLIB_LINE = '  HobLib|MdePkg/Library/DxeHobLib/DxeHobLib.inf\n'

RAW_BLOCK_OLD = """    include = pkg / 'Include'
    for required in ('APRIORI.inc', 'DXE.inc', 'RAW.inc'):
        check.require((include / required).is_file(), f'{include / required} missing')
"""

RAW_BLOCK_NEW = """    # The include files the FDF actually pulls in, not a fixed upstream list:
    # this package splits the ram-disk module group into RAM.inc where upstream
    # keeps raw FFS blobs in RAW.inc, and check_modules expands whatever the
    # FDF references instead of assuming a name.
    fdf = pkg / 'nx769j.fdf'
    if fdf.is_file():
        for included in re.findall(r'^\\s*!include\\s+(\\S+)\\s*$', fdf.read_text(encoding='utf-8'), re.MULTILINE):
            check.require((pkg / included).is_file(), f'{pkg / included} missing')
    else:
        check.require(False, f'{fdf} missing')
"""

EXPAND_ADD = '''

def expanded_body(pkg: Path) -> str:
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
            target = (path.parent / match.group(1)).resolve()
            lines.append(expand(target, depth + 1) if target.is_file() else line)
        return '\\n'.join(lines)

    return expand(fdf, 0)
'''

CHECK_OLD = """def check_modules(uefi: Path, pkg: Path, check: Check) -> None:
    dsc_text = (pkg / 'nx769j.dsc').read_text(encoding='utf-8') if (pkg / 'nx769j.dsc').is_file() else ''
    fdf_text = (pkg / 'nx769j.fdf').read_text(encoding='utf-8') if (pkg / 'nx769j.fdf').is_file() else ''
"""

CHECK_NEW = """def check_modules(uefi: Path, pkg: Path, check: Check) -> None:
    dsc_text = (pkg / 'nx769j.dsc').read_text(encoding='utf-8') if (pkg / 'nx769j.dsc').is_file() else ''
    fdf_text = expanded_body(pkg)
"""


def patch_text(path: Path, old: str, new: str, label: str) -> bool:
    text = path.read_text(encoding='utf-8')
    if new in text:
        print(f'{label}: already patched')
        return False
    if old not in text:
        print(f'{label}: ANCHOR NOT FOUND in {path}')
        sys.exit(1)
    out = text.replace(old, new, 1)
    path.write_text(out, encoding='utf-8')
    diff = difflib.unified_diff(text.splitlines(True), out.splitlines(True),
                                fromfile=str(path), tofile=str(path) + ' (patched)', n=3)
    print(''.join(diff))
    return True


def main() -> int:
    for dsc in (DEVICE / PKG / 'nx769j.dsc', UEFI / UEFI_PKG / 'nx769j.dsc'):
        if not dsc.is_file():
            print(f'skip (missing): {dsc}')
            continue
        patch_text(dsc, HOBLIB_ANCHOR, HOBLIB_ANCHOR + HOBLIB_LINE, f'HobLib {dsc}')

    checker = DEVICE / 'scripts/check-nx769j-firmware.py'
    patch_text(checker, RAW_BLOCK_OLD, RAW_BLOCK_NEW, 'checker RAW.inc')
    text = checker.read_text(encoding='utf-8')
    if 'def expanded_body(' not in text:
        anchor = 'def check_modules('
        text = text.replace(anchor, EXPAND_ADD.lstrip('\n') + '\n\n' + anchor, 1)
        checker.write_text(text, encoding='utf-8')
        print('checker: inserted expanded_body()')
    patch_text(checker, CHECK_OLD, CHECK_NEW, 'checker check_modules')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
