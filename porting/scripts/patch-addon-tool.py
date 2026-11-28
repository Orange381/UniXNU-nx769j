#!/usr/bin/env python3
"""Make make-nx769j-gpu-addon.py usable without a real codesign(1).

1. cdhash() prefers out/cdhashes.json (written by the macOS CI run), then a real
   codesign, then a pure-Python Mach-O fallback that hashes the CodeDirectory.
2. A missing vktest/mtltest no longer aborts: only the binaries that exist are
   packed, and the client list is filtered to match.

Idempotent; prints a unified diff of what it changed.
"""
import difflib
from pathlib import Path

TOOL = Path('/root/unixnu/UniXNU-NX769J/scripts/make-nx769j-gpu-addon.py')

OLD_CDHASH = """def cdhash(path):
    detail = subprocess.run(['codesign', '--display', '--verbose=4', str(path)], capture_output=True, text=True, check=True).stderr
    return re.search(r'^CDHash=([a-f0-9]{40})$', detail, re.M)[1]
"""

NEW_CDHASH = '''def macho_cdhash(path):
    """SHA-256 of the embedded CodeDirectory, truncated to 20 bytes."""
    data = path.read_bytes()
    magic = struct.unpack_from('<I', data)[0]
    if magic == 0xbebafeca:
        data = data[struct.unpack_from('>I', data, 4)[0]:]
        magic = struct.unpack_from('<I', data)[0]
    if magic != 0xfeedfacf:
        raise SystemExit(f'{path}: not a 64-bit Mach-O')
    ncmds = struct.unpack_from('<I', data, 16)[0]
    offset = 32
    for _ in range(ncmds):
        cmd, size = struct.unpack_from('<II', data, offset)
        if cmd == 0x1d:
            blob_off, blob_size = struct.unpack_from('<II', data, offset + 8)
            blob = data[blob_off:blob_off + blob_size]
            if struct.unpack_from('>I', blob)[0] != 0xfade0cc0:
                raise SystemExit(f'{path}: unexpected superblob')
            count = struct.unpack_from('>I', blob, 8)[0]
            for index in range(count):
                kind, at = struct.unpack_from('>II', blob, 12 + 8 * index)
                if kind == 0:
                    length = struct.unpack_from('>I', blob, at + 4)[0]
                    return hashlib.sha256(blob[at:at + length]).hexdigest()[:40]
            raise SystemExit(f'{path}: no CodeDirectory in the signature')
        offset += size
    raise SystemExit(f'{path}: not signed (no LC_CODE_SIGNATURE); sign it on the macOS runner')


def cdhash(path):
    recorded = OUT / 'cdhashes.json'
    if recorded.is_file():
        entry = json.loads(recorded.read_text()).get(Path(path).name)
        if entry:
            return entry
    detail = subprocess.run(['codesign', '--display', '--verbose=4', str(path)], capture_output=True, text=True).stderr
    match = re.search(r'^CDHash=([a-f0-9]{40})$', detail, re.M)
    if match:
        return match[1]
    return macho_cdhash(Path(path))
'''

OLD_FILES = """    bundle = OUT / 'NativeAdrenoMetal.bundle'
    executables = [bundle / 'NativeAdrenoMetal', bundle / 'libvulkan_freedreno.dylib', OUT / 'vktest', OUT / 'mtltest']
    for path in executables + [bundle / 'Info.plist']:
        if not path.is_file():
            sys.exit(f'missing {path}: run scripts/build-nx769j-metal.sh first')
    files = [
        ('addons/NativeAdrenoMetal.bundle/NativeAdrenoMetal', 0o755, executables[0]),
        ('addons/NativeAdrenoMetal.bundle/Info.plist', 0o644, bundle / 'Info.plist'),
        ('addons/NativeAdrenoMetal.bundle/libvulkan_freedreno.dylib', 0o755, executables[1]),
        ('bin/vktest', 0o755, executables[2]),
        ('bin/mtltest', 0o755, executables[3]),
    ]
"""

NEW_FILES = """    bundle = OUT / 'NativeAdrenoMetal.bundle'
    executables = [bundle / 'NativeAdrenoMetal', bundle / 'libvulkan_freedreno.dylib', OUT / 'vktest', OUT / 'mtltest']
    for path in [executables[0], executables[1], bundle / 'Info.plist']:
        if not path.is_file():
            sys.exit(f'missing {path}: run scripts/build-nx769j-metal.sh first')
    files = [
        ('addons/NativeAdrenoMetal.bundle/NativeAdrenoMetal', 0o755, executables[0]),
        ('addons/NativeAdrenoMetal.bundle/Info.plist', 0o644, bundle / 'Info.plist'),
        ('addons/NativeAdrenoMetal.bundle/libvulkan_freedreno.dylib', 0o755, executables[1]),
    ]
    if executables[2].is_file():
        files.append(('bin/vktest', 0o755, executables[2]))
    if executables[3].is_file():
        files.append(('bin/mtltest', 0o755, executables[3]))
    kept = {path.name for path in executables if path.is_file()}
    clients = ','.join(name for name in clients.split(',')
                       if f'{name}.bundle' not in name and (name in kept or name == 'vktest' and 'vktest' in kept))
    executables = [path for path in executables if path.is_file()]
"""


def main():
    text = TOOL.read_text()
    changed = False
    if 'def macho_cdhash(' not in text:
        text = text.replace(OLD_CDHASH, NEW_CDHASH)
        changed = True
    if "files.append(('bin/vktest'" not in text:
        text = text.replace(OLD_FILES, NEW_FILES)
        changed = True
    if 'import hashlib' not in text:
        text = text.replace('import re\n', 'import hashlib\nimport re\n', 1)
        changed = True
    if 'import json' not in text:
        text = text.replace('import hashlib\n', 'import hashlib\nimport json\n', 1)
        changed = True
    if not changed:
        print('make-nx769j-gpu-addon.py already patched')
        return
    original = TOOL.read_text()
    diff = difflib.unified_diff(original.splitlines(True), text.splitlines(True),
                                'a/scripts/make-nx769j-gpu-addon.py',
                                'b/scripts/make-nx769j-gpu-addon.py')
    print(''.join(diff))
    TOOL.write_text(text)
    print('patched', TOOL)


if __name__ == '__main__':
    main()
