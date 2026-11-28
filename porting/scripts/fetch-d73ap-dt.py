#!/usr/bin/env python3
"""Pull just the iPhone 14 Pro (D73AP) device tree out of its iOS 16.5 IPSW.

The IPSW is a 6.9 GB ZIP on Apple's CDN and the link here is flaky, so this
never downloads the whole thing: it range-reads the end of the archive for the
ZIP central directory, finds Firmware/all_flash/DeviceTree.d73ap.im4p, and
range-reads only that entry. The IM4P payload is a flattened device tree; the
script locates the FDT magic, walks the structure block and prints the
properties the porting tooling needs (model, target-type, compatible,
unique-model, product-name, artwork-*, wifi/baseband chipset, graphics class).

Usage: python3 fetch-d73ap-dt.py [--json OUT]
"""
import argparse
import json
import os
import struct
import subprocess
import sys
import tempfile
import time
import urllib.request
import zlib

URL = ('https://updates.cdn-apple.com/2023SpringFCS/fullrestores/032-85600/'
       'F6B05E06-675E-4435-9777-33AC4EF00A8A/iPhone15,2_16.5_20F66_Restore.ipsw')
NEEDLE = 'DeviceTree.d73ap.im4p'
FDT_MAGIC = b'\xd0\x0d\xfe\xed'


def rangefetch(url, start, end, tries=6):
    """Inclusive byte range with retries; the CDN resets long-lived sockets."""
    for attempt in range(tries):
        try:
            request = urllib.request.Request(url, headers={'Range': 'bytes=%d-%d' % (start, end),
                                                           'User-Agent': 'curl/8'})
            with urllib.request.urlopen(request, timeout=90) as response:
                body = response.read()
            if len(body) == end - start + 1:
                return body
            raise IOError('short range read: %d of %d' % (len(body), end - start + 1))
        except Exception as error:  # noqa: BLE001 - retry anything transport related
            if attempt == tries - 1:
                raise
            print('range %d-%d: %s; retry' % (start, end, error), file=sys.stderr)
            time.sleep(2 + attempt)
    raise IOError('unreachable')


def content_length(url):
    request = urllib.request.Request(url, method='HEAD', headers={'User-Agent': 'curl/8'})
    with urllib.request.urlopen(request, timeout=60) as response:
        return int(response.headers['Content-Length'])


def central_directory(url, size):
    """Read the EOCD (and Zip64 EOCD when present) and return the directory bytes."""
    tail = rangefetch(url, max(0, size - 65536), size - 1)
    index = tail.rfind(b'PK\x05\x06')
    if index < 0:
        raise SystemExit('no EOCD in the last 64 KiB')
    (_, disk, cd_disk, count_disk, count, cd_size, cd_offset, _comment) = struct.unpack_from('<4s4H2LH', tail, index)
    if cd_offset == 0xFFFFFFFF or cd_size == 0xFFFFFFFF:
        # The Zip64 end-of-central-directory *locator* sits right before the classic EOCD and
        # carries the absolute offset of the Zip64 EOCD record. Reading the record's own
        # "size of record" field instead yields a nonsense offset (HTTP 416).
        locator = tail.rfind(b'PK\x06\x07', max(0, index - 20), index)
        if locator < 0:
            raise SystemExit('Zip64 EOCD locator missing')
        record_offset = struct.unpack_from('<Q', tail, locator + 8)[0]
        if not 0 < record_offset < size - 56:
            raise SystemExit('Zip64 EOCD offset 0x%x outside the archive (%d bytes)' % (record_offset, size))
        record = rangefetch(url, record_offset, record_offset + 55)
        if record[:4] != b'PK\x06\x06':
            raise SystemExit('no Zip64 EOCD record at 0x%x' % record_offset)
        count = struct.unpack_from('<Q', record, 32)[0]
        cd_size = struct.unpack_from('<Q', record, 40)[0]
        cd_offset = struct.unpack_from('<Q', record, 48)[0]
        if not 0 < cd_offset < size:
            raise SystemExit('central directory offset 0x%x outside the archive' % cd_offset)
    print('entries %d, directory %d bytes at %d' % (count, cd_size, cd_offset), file=sys.stderr)
    data = bytearray()
    chunk = 262144
    position = cd_offset
    while len(data) < cd_size:
        data += rangefetch(url, position, min(position + chunk, cd_offset + cd_size) - 1)
        position = cd_offset + len(data)
    return bytes(data[:cd_size])


def find_entry(directory, needle):
    position = 0
    while position + 46 <= len(directory):
        if directory[position:position + 4] != b'PK\x01\x02':
            raise SystemExit('bad central directory record at %d' % position)
        # central directory record: sig, 6H (version made/needed, flags, method, time, date),
        # 3L (crc, csize, usize), 5H (name/extra/comment lengths, disk, int attr), 2L (ext attr, offset)
        (_, _, _, flags, method, _, _, crc, csize, usize, name_len, extra_len, comment_len,
         disk, _, _, offset) = struct.unpack_from('<4s6H3L5H2L', directory, position)
        name = directory[position + 46:position + 46 + name_len].decode('utf-8', 'replace')
        if csize == 0xFFFFFFFF or usize == 0xFFFFFFFF or offset == 0xFFFFFFFF:
            extra = directory[position + 46 + name_len:position + 46 + name_len + extra_len]
            field = 0
            while field + 4 <= len(extra):
                tag, length = struct.unpack_from('<HH', extra, field)
                if tag == 0x0001:
                    values = extra[field + 4:field + 4 + length]
                    cursor = 0
                    if usize == 0xFFFFFFFF and cursor + 8 <= len(values):
                        usize = struct.unpack_from('<Q', values, cursor)[0]
                        cursor += 8
                    if csize == 0xFFFFFFFF and cursor + 8 <= len(values):
                        csize = struct.unpack_from('<Q', values, cursor)[0]
                        cursor += 8
                    if offset == 0xFFFFFFFF and cursor + 8 <= len(values):
                        offset = struct.unpack_from('<Q', values, cursor)[0]
                        cursor += 8
                field += 4 + length
        if needle in name:
            return {'name': name, 'method': method, 'csize': csize, 'usize': usize, 'offset': offset,
                    'crc': crc}
        position += 46 + name_len + extra_len + comment_len
    return None


def entry_bytes(url, entry):
    header = rangefetch(url, entry['offset'], entry['offset'] + 29)
    name_len, extra_len = struct.unpack_from('<HH', header, 26)
    start = entry['offset'] + 30 + name_len + extra_len
    raw = rangefetch(url, start, start + entry['csize'] - 1)
    if entry['method'] == 0:
        return raw
    if entry['method'] == 8:
        return zlib.decompress(raw, -15)
    raise SystemExit('unsupported compression method %d' % entry['method'])


def unwrap_im4p(payload):
    """Return the device tree bytes inside an IMG4/IM4P wrapper (LZFSE or raw)."""
    if payload.find(FDT_MAGIC) >= 0:
        return payload
    if payload[:4] == b'bvx2':
        return lzfse_decode(payload)
    if b'bvx2' in payload:
        return lzfse_decode(payload[payload.find(b'bvx2'):])
    # DER-style IM4P: SEQUENCE { OCTET STRING "IM4P", OCTET STRING type, OCTET STRING version,
    # OCTET STRING payload } where the payload is an LZFSE stream ("bvx2").
    position = 0

    def length():
        nonlocal position
        first = payload[position]
        position += 1
        if first < 0x80:
            return first
        count = first & 0x7f
        value = int.from_bytes(payload[position:position + count], 'big')
        position += count
        return value

    def item():
        nonlocal position
        if payload[position] != 0x04:
            raise SystemExit('IM4P: expected OCTET STRING at %d' % position)
        position += 1
        size = length()
        value = payload[position:position + size]
        position += size
        return value

    if payload[position] != 0x30:
        raise SystemExit('IM4P: not a DER SEQUENCE')
    position += 1
    length()
    if item() != b'IM4P':
        raise SystemExit('IM4P: missing IM4P marker')
    item()   # image type, e.g. "dtre"
    item()   # build string, e.g. "EmbeddedDeviceTrees-7153.122.1"
    body = item()
    if body[:4] != b'bvx2':
        raise SystemExit('IM4P: payload is not an LZFSE stream (%r)' % body[:4])
    return lzfse_decode(body)


def lzfse_decode(stream):
    with tempfile.NamedTemporaryFile(delete=False, suffix='.bvx2') as handle:
        handle.write(stream)
        source = handle.name
    target = source + '.raw'
    subprocess.run(['lzfse', '-decode', '-i', source, '-o', target], check=True)
    with open(target, 'rb') as handle:
        body = handle.read()
    os.unlink(source)
    os.unlink(target)
    return body


def parse_fdt(data):
    """Return a list of (node path, property, value) for a flattened device tree."""
    index = data.find(FDT_MAGIC)
    if index < 0:
        raise SystemExit('no FDT magic in the payload')
    blob = data[index:]
    (magic, total, off_struct, off_strings, off_rsv, version, last_comp, _, size_strings,
     size_struct) = struct.unpack_from('>10I', blob, 0)
    strings = blob[off_strings:off_strings + size_strings]
    position = off_struct
    path = []
    properties = []
    while position < off_struct + size_struct:
        token, = struct.unpack_from('>I', blob, position)
        position += 4
        if token == 1:  # FDT_BEGIN_NODE
            end = blob.index(b'\0', position)
            name = blob[position:end].decode('utf-8', 'replace')
            position = (end + 4) & ~3
            path.append(name)
        elif token == 2:  # FDT_END_NODE
            if path:
                path.pop()
        elif token == 3:  # FDT_PROP
            length, name_offset = struct.unpack_from('>II', blob, position)
            position += 8
            value = blob[position:position + length]
            position = (position + length + 3) & ~3
            key = strings[name_offset:strings.index(b'\0', name_offset)].decode('utf-8', 'replace')
            properties.append(('/', '.'.join(filter(None, path)), key, value))
        elif token == 4:  # FDT_NOP
            continue
        elif token == 9:  # FDT_END
            break
        else:
            raise SystemExit('bad FDT token 0x%x at %d' % (token, position))
    return properties


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--json', default='/root/ipsw/d73ap-device-tree.json')
    arguments = parser.parse_args()
    size = content_length(URL)
    print('IPSW %d bytes' % size, file=sys.stderr)
    directory = central_directory(URL, size)
    entry = find_entry(directory, NEEDLE)
    if entry is None:
        raise SystemExit('no %s in the archive' % NEEDLE)
    print('entry %s: %d -> %d bytes at %d' % (entry['name'], entry['csize'], entry['usize'], entry['offset']),
          file=sys.stderr)
    payload = entry_bytes(URL, entry)
    open('/root/ipsw/DeviceTree.d73ap.im4p', 'wb').write(payload)
    payload = unwrap_im4p(payload)
    open('/root/ipsw/DeviceTree.d73ap.raw', 'wb').write(payload)
    properties = parse_fdt(payload)
    wanted = ('model', 'target-type', 'compatible', 'unique-model', 'product-name',
              'product-description', 'artwork-device-subtype', 'artwork-scale-factor',
              'artwork-device-idiom', 'artwork-display-gamut', 'wifi-chipset', 'baseband-chipset',
              'graphics-featureset-class', 'graphics-featureset-fallbacks',
              'compatible-device-fallback', 'board-id', 'chip-id', 'regulatory-model-number',
              'product-type', 'region-code', 'sub-product-type')
    print('== root /device-tree ==')
    found = {}
    for path, key, value in properties:
        if path != '/device-tree':
            continue
        try:
            text = value.rstrip(b'\0').decode('utf-8')
        except UnicodeDecodeError:
            text = value.hex()
        if key in wanted:
            found[key] = text
            print('  %-32s %s' % (key, text))
    print('== /product ==')
    product = {}
    for path, key, value in properties:
        if path != '/product':
            continue
        if len(value) == 4:
            text = str(struct.unpack('>I', value)[0])
        else:
            text = value.rstrip(b'\0').decode('utf-8', 'replace')
        product[key] = text
        print('  %-32s %s' % (key, text))
    json.dump({'device_tree': found, 'product': product}, open(arguments.json, 'w'), indent=2)
    print('wrote', arguments.json)


if __name__ == '__main__':
    main()
