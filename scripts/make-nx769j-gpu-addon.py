#!/usr/bin/env python3
"""Pack the NX769J GPU userland (scripts/build-nx769j-metal.sh output) into a GPU addon for the boot payload, and the trust bundle
that lets AMFI run it.

  make-nx769j-gpu-addon.py TRUST_IN ADDON_OUT TRUST_OUT [--clients NAME,...]

The addon is UniXNU's NGPUADD2 file (scripts/make-gpu-addon.py layout: "NGPUADD2", u32 count, u32 0, u64 total bytes; per file
u32 path bytes with its NUL, u32 mode, u64 size, u64 compressed size, the path padded to 8, the zlib stream padded to 8). The
kernel (zzy-native-gpu-addon-mount, boot-arg sheng-gpu-addon=1) writes each file to /private/var/ngpu/<path> and mounts
/private/var/ngpu/addons over /System/Library/Extensions, where Metal's discovery loads NativeAdrenoMetal.bundle:

  addons/NativeAdrenoMetal.bundle/NativeAdrenoMetal, Info.plist, libvulkan_freedreno.dylib (Turnip, found next to the plugin)
  addons/NativeAdrenoMetal.clients   the processes the plugin gives a device to (default vktest,mtltest; backboardd is left out)
  bin/vktest, bin/mtltest             the test programs (nx769j-execswap runs vktest in place of /usr/sbin/bluetoothd)

TRUST_OUT is TRUST_IN (the owner trust bundle the payload already uses) with one more version-2 module holding the CDHashes of
the four executables (UniXNU scripts/trust-append-module.py layout)."""
import plistlib
import hashlib
import json
import re
import struct
import subprocess
import sys
import uuid
import os
import zlib
from pathlib import Path

DEVICE = Path(__file__).resolve().parents[1]
OUT = DEVICE / '.cache/gpu-user/out'


def pad(data):
    return data + bytes(-len(data) % 8)


def macho_cdhash(path):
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


def main():
    args = sys.argv[1:]
    # UIKit processes have to be on this list or the plugin refuses them the
    # device; the test binaries stay last so a bare run still can self-check.
    clients = ('* !FitnessWidget')
    publish_note = ('addons/NativeAdrenoMetal.publish'   # marker: the plugin enters published mode
                    ' and hands the GPU to any process listed in .clients\n')
    if '--clients' in args:
        at = args.index('--clients')
        clients = args[at + 1]
        del args[at:at + 2]
    if len(args) != 3:
        sys.exit(__doc__)
    trust_in, addon_out, trust_out = (Path(a) for a in args)
    bundle = OUT / 'NativeAdrenoMetal.bundle'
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

    # The dynamic island dylib rides along with the GPU user space: the kernel's
    # nx769j-island hook loads it into SpringBoard at exec time, so it has to be
    # on the trust cache just like the plugin binaries.
    island = OUT / 'libisland.dylib'
    if island.is_file():
        files.append(('lib/libisland.dylib', 0o755, island))

    # A launchd job that runs the Vulkan self-test once at boot with its output on the console: the GPU handoff and rendering can then
    # be judged without a working UI. It is installed beside the plugin and mounted over /System/Library/LaunchDaemons with it.
    gputest = OUT / 'org.unixnu.gputest.plist'
    gputest.write_text("""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>Label</key><string>org.unixnu.gputest</string>
<key>ProgramArguments</key><array><string>/private/var/ngpu/bin/vktest</string></array>
<key>RunAtLoad</key><true/>
<key>StandardOutPath</key><string>/dev/console</string>
<key>StandardErrorPath</key><string>/dev/console</string>
</dict></plist>
""")
    if (OUT / 'vktest').is_file():
        files.append(('daemons/org.unixnu.gputest.plist', 0o644, gputest))

    # A second job that only lists directories: if its output appears on the console, launchd does load the jobs this mount puts in
    # /System/Library/LaunchDaemons, and the GPU test job's silence is its own problem (exec, trust cache) rather than launchd's.
    probe = OUT / 'org.unixnu.probe.plist'
    probe.write_text("""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>Label</key><string>org.unixnu.probe</string>
<key>ProgramArguments</key><array>
<string>/bin/ls</string><string>-laG</string>
<string>/private/var/ngpu</string><string>/private/var/ngpu/bin</string>
<string>/private/var/ngpu/addons</string><string>/System/Library/LaunchDaemons</string>
</array>
<key>EnvironmentVariables</key><dict>
<key>LSCOLORS</key><string>exfxcxdxbxegedabagacad</string>
<key>CLICOLOR</key><string>1</string>
</dict>
<key>RunAtLoad</key><true/>
<key>StandardOutPath</key><string>/dev/console</string>
<key>StandardErrorPath</key><string>/dev/console</string>
</dict></plist>
""")
    files.append(('daemons/org.unixnu.probe.plist', 0o644, probe))
    seen, ordered = set(), []
    for name in (part.strip() for part in clients.split(',')):
        if not name or '/' in name or '\\' in name or name.endswith('.bundle'):
            continue
        if name in seen:
            continue
        seen.add(name)
        ordered.append(name)
    clients = ','.join(ordered)
    if not clients:
        sys.exit('--clients resolved to an empty allowlist')
    executables = [path for path in executables if path.is_file()]
    if island.is_file():
        executables.append(island)
    body = b''
    for name, mode, path in files:
        data = path.read_bytes()
        encoded = name.encode() + b'\0'
        packed = zlib.compress(data, 9)
        body += struct.pack('<IIQQ', len(encoded), mode, len(data), len(packed)) + pad(encoded) + pad(packed)
    # The daemons this port cannot drive yet: no baseband at all (the X75 is an external modem with no driver), no Wi-Fi or
    # Bluetooth firmware, and the ScreenTime stack needs services that are not here. launchd reads this list once at startup,
    # so they are never spawned instead of crash-looping into its corpse limit.
    dead = ('com.apple.CommCenter', 'com.apple.CommCenterMobileHelper', 'com.apple.CommCenterRootHelper',
            'com.apple.ScreenTimeAgent', 'com.apple.gpsd', 'com.apple.sharingd', 'com.apple.rapportd',
            'com.apple.nfcd', 'com.apple.wifid', 'com.apple.bluetoothd', 'com.apple.coreduetd', 'com.apple.healthd',
            'com.apple.biometrickitd', 'com.apple.CKContainerAgent', 'com.apple.sntpd', 'com.apple.webinspectord',
            'com.apple.accessoryd', 'com.apple.nearbyd', 'com.apple.dietapplecamerad')
    disabled = ('<?xml version="1.0" encoding="UTF-8"?>\n'
                '<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">\n'
                '<plist version="1.0"><dict>\n' +
                ''.join('<key>%s</key><true/>\n' % name for name in dead) +
                '</dict></plist>\n').encode()
    listed = ('addons/NativeAdrenoMetal.clients', 0o644, (clients.replace(',', '\n') + '\n').encode())
    encoded = listed[0].encode() + b'\0'
    packed = zlib.compress(listed[2], 9)
    body += struct.pack('<IIQQ', len(encoded), listed[1], len(listed[2]), len(packed)) + pad(encoded) + pad(packed)
    # published mode marker: the plugin only enters it when this file exists beside the bundle
    marker = b'1\n'
    encoded = b'addons/NativeAdrenoMetal.publish\0'
    packed = zlib.compress(marker, 9)
    body += struct.pack('<IIQQ', len(encoded), 0o644, len(marker), len(packed)) + pad(encoded) + pad(packed)
    count = len(files) + 2

    # NX769J: shadow the daemons that cannot run without hardware we do not
    # drive yet.  launchd reads Disabled from the LaunchDaemons plist, and our
    # ngpu/daemons bindfs union already sits on top of that directory.
    nx_dead = os.environ.get('NX_DEAD_DAEMONS',
        'com.apple.CommCenter,com.apple.CommCenterMobileHelper,'
        'com.apple.CommCenterRootHelper,com.apple.mediaserverd,'
        'com.apple.coreaudiod,com.apple.bluetoothd,com.apple.accessoryd,'
        'com.apple.nearbyd,com.apple.AuthenticationServicesAgent,'
        'com.apple.dietapplecamerad,com.apple.sntpd,com.apple.webinspectord,'
        'com.apple.locationd,com.apple.ScreenTimeAgent,com.apple.healthd,'
        'com.apple.rapportd,com.apple.sharingd,com.apple.nfcd,'
        'com.apple.biometrickitd,com.apple.CKContainerAgent').split(',')
    for nx_name in [n.strip() for n in nx_dead if n.strip()]:
        # A neutral job: launchd still loads it (so nothing else waiting on the label fails), but there is no RunAtLoad
        # and no MachServices entry to trigger it, so the daemon never starts. Disabled is kept for the builds where the
        # launchd database is writable.
        nx_body = ('<?xml version="1.0" encoding="UTF-8"?>\n'
                   '<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" '
                   '"http://www.apple.com/DTDs/PropertyList-1.0.dtd">\n'
                   '<plist version="1.0"><dict>'
                   f'<key>Label</key><string>{nx_name}</string>'
                   '<key>ProgramArguments</key><array><string>/usr/bin/true</string></array>'
                   '<key>RunAtLoad</key><false/>'
                   '<key>KeepAlive</key><false/>'
                   '<key>Disabled</key><true/></dict></plist>\n').encode()
        for nx_prefix in ('daemons/', 'agents/'):
            nx_path = (nx_prefix + nx_name + '.plist').encode() + b'\0'
            nx_packed = zlib.compress(nx_body, 9)
            body += struct.pack('<IIQQ', len(nx_path), 0o644, len(nx_body), len(nx_packed))
            body += pad(nx_path) + pad(nx_packed)
            count = count + 1
    Path(addon_out).write_bytes(b'NGPUADD2' + struct.pack('<IIQ', count, 0, 24 + len(body)) + body)

    data = trust_in.read_bytes()
    n = struct.unpack_from('<I', data)[0]
    starts = list(struct.unpack_from(f'<{n}I', data, 4)) + [len(data)]
    modules = [data[starts[i]:starts[i + 1]] for i in range(n)]
    hashes = sorted({bytes.fromhex(cdhash(p)) for p in executables})
    ident = uuid.uuid5(uuid.NAMESPACE_URL, 'org.unixnu.nx769j.gpu:' + ''.join(h.hex() for h in hashes)).bytes
    modules.append(struct.pack('<I16sI', 2, ident, len(hashes)) + b''.join(h + bytes([2, 0, 0, 0]) for h in hashes))
    cursor, offsets = 4 + 4 * len(modules), []
    for m in modules:
        offsets.append(cursor)
        cursor += len(m)
    Path(trust_out).write_bytes(struct.pack('<I', len(modules)) + struct.pack(f'<{len(modules)}I', *offsets) + b''.join(modules))
    print(f'addon {addon_out}: {count} files; trust {trust_out}: {len(modules)} modules, owner GPU module',
          ' '.join(h.hex() for h in hashes))


if __name__ == '__main__':
    main()
