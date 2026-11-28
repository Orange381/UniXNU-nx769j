#!/usr/bin/env python3
"""Extract named properties from Apple's EDT (EmbeddedDeviceTrees) blob.

The iOS 16.5 `DeviceTree.d73ap.im4p` body is not a flattened device tree: after
LZFSE decompression it is a table whose records are

    char name[32]   NUL padded
    uint32 size     bit 31 = the value is a syscfg/macaddr reference
    char value[align4(size)]

Node boundaries carry their own 8-byte markers, so rather than walking the whole
stream this tool searches for each wanted property name at a record boundary and
validates that the size field right after the 32-byte name produces an in-range
value. Candidates that fail validation are reported, never guessed.

Usage: extract-edt-keys.py [blob] [--json OUT]
"""
import argparse
import json
import re
import struct
import sys

WANTED = [
    'target-type', 'target-sub-type', 'compatible', 'model', 'unique-model', 'model-number',
    'product-name', 'product-description', 'product-id', 'product-type', 'platform-name',
    'artwork-device-subtype', 'artwork-scale-factor', 'artwork-device-idiom',
    'artwork-display-gamut', 'wifi-chipset', 'baseband-chipset', 'graphics-featureset-class',
    'graphics-featureset-fallbacks', 'compatible-device-fallback', 'regulatory-model-number',
    'board-id', 'chip-id', 'display-scale', 'region-info', 'device_type',
]


def candidates(blob, key):
    """Yield (offset, size, value) for every record-boundary hit of `key`."""
    needle = key.encode() + b'\0'
    for match in re.finditer(re.escape(needle), blob):
        start = match.start()
        if start < 8 or (start - 8) % 4:
            continue
        size = struct.unpack_from('<I', blob, start + 32)[0]
        length = size & 0x7fffffff
        value = blob[start + 36:start + 36 + length]
        if not (0 < length <= 0x1000 and len(value) == length):
            continue
        yield start, size, value


def render(size, value):
    if size & 0x80000000:
        return '<ref %s>' % value.rstrip(b'\0').decode('utf-8', 'replace')
    if not value.strip(b'\0'):
        return '<empty>'
    text = value.rstrip(b'\0')
    if all(32 <= byte < 127 for byte in text):
        # Multi-string values (e.g. root "compatible") keep their NUL separators.
        return text.decode().replace('\0', ' | ')
    if len(value) in (1, 2, 4, 8):
        return str(int.from_bytes(value, 'little'))
    return '<bytes %s>' % value.hex()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('blob', nargs='?', default='/root/ipsw/DeviceTree.d73ap.raw')
    parser.add_argument('--json', default='/root/ipsw/d73ap-edt-keys.json')
    arguments = parser.parse_args()
    blob = open(arguments.blob, 'rb').read()
    table = {}
    for key in WANTED:
        hits = list(candidates(blob, key))
        table[key] = [{'offset': offset, 'size': size & 0x7fffffff, 'reference': bool(size & 0x80000000),
                       'value': render(size, value)} for offset, size, value in hits]
        if not hits:
            print('%-32s <absent>' % key)
            continue
        for hit in table[key]:
            print('%-32s @%06x %-40s %s' % (key, hit['offset'], hit['value'],
                                            '(ref)' if hit['reference'] else ''))
    json.dump(table, open(arguments.json, 'w'), indent=2)
    print('\nwrote', arguments.json, file=sys.stderr)


if __name__ == '__main__':
    main()
