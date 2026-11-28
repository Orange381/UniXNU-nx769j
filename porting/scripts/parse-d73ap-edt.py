#!/usr/bin/env python3
"""Parse Apple's "EDT" (EmbeddedDeviceTrees) property stream.

iOS 16.5 no longer ships DeviceTree.d73ap.im4p as a flattened device tree: the
IM4P body is an LZFSE ("bvx2") stream that decompresses to a flat table of
properties. Each record is

    char name[32]      NUL padded
    uint32 size        bit 31 set = value is a reference string (syscfg/...)
    char value[align4(size)]

The table starts 8 bytes into the blob (two u32 counters). Values whose top bit
is set are resolved by iBoot from syscfg/macaddr at runtime, so they are printed
as "<reference>" and never used as literals.
"""
import argparse
import json
import struct
import sys

INTERESTING = {
    'target-type', 'target-sub-type', 'compatible', 'model', 'unique-model', 'model-number',
    'product-name', 'product-description', 'product-id', 'product-type', 'platform-name',
    'artwork-device-subtype', 'artwork-scale-factor', 'artwork-device-idiom',
    'artwork-display-gamut', 'wifi-chipset', 'baseband-chipset', 'graphics-featureset-class',
    'graphics-featureset-fallbacks', 'compatible-device-fallback', 'regulatory-model-number',
    'board-id', 'chip-id', 'config-number', 'region-info', 'device_type', 'sub-product-type',
    'thin-bezel', 'proximity-sensor', 'bootrom', 'serial-number', 'mlb-serial-number',
    'display-resolution', 'screen-resolution', 'display-scale',
}


def parse(blob):
    """Walk the property stream, resyncing by 4 bytes when a record does not fit.

    Node boundaries in this table are not marked with a record of their own, so the
    walker validates each candidate (printable 32-byte name, sane size, value in
    range) and steps over anything that does not look like a record.
    """
    records = []
    position = 8
    limit = len(blob) - 40
    while position < limit:
        name = blob[position:position + 32].split(b'\0', 1)[0]
        size = struct.unpack_from('<I', blob, position + 32)[0]
        length = size & 0x7fffffff
        start = position + 36
        good = (name and all(32 <= byte < 127 for byte in name)
                and 0 < length <= 0x1000 and start + length <= len(blob))
        if not good:
            position += 4
            continue
        records.append((name.decode(), bool(size & 0x80000000), blob[start:start + length]))
        position = start + ((length + 3) & ~3)
    return records


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('blob', nargs='?', default='/root/ipsw/DeviceTree.d73ap.raw')
    parser.add_argument('--json', default='/root/ipsw/d73ap-edt.json')
    arguments = parser.parse_args()
    records = parse(open(arguments.blob, 'rb').read())
    print('records: %d' % len(records), file=sys.stderr)
    table = {}
    for name, reference, value in records:
        if name not in INTERESTING:
            continue
        if reference:
            text = '<ref %s>' % value.rstrip(b'\0').decode('utf-8', 'replace')
        elif len(value) == 4 and any(byte >= 0x80 for byte in value[3:4]):
            text = str(struct.unpack('<I', value)[0])
        else:
            stripped = value.rstrip(b'\0')
            try:
                text = stripped.decode('utf-8')
                if not text.isprintable():
                    raise UnicodeDecodeError('utf-8', b'', 0, 1, 'not printable')
            except UnicodeDecodeError:
                if len(value) == 4:
                    text = str(struct.unpack('<I', value)[0])
                else:
                    text = '<bytes %s>' % value.hex()
        table.setdefault(name, []).append(text)
        print('%-32s %s' % (name, text))
    json.dump(table, open(arguments.json, 'w'), indent=2)
    print('wrote', arguments.json, file=sys.stderr)


if __name__ == '__main__':
    main()
