import pathlib
D = pathlib.Path('/root/unixnu/UniXNU-NX769J')

device_only = """# NX769J device series, applied after the shared arch, soc and OS series.
# The 16.5 port inlined all four series into this one file because the shared
# ones targeted xnu-8796.101.5. With ipados-17.7.11-21H461 the shared series
# match the profile's XNU (10063.141.1), so they are referenced directly and
# this file keeps only what is specific to this board.
nx769j-verbose-text-console.patch
nx769j-owner-verified-root.patch
nx769j-userland-trace.patch
nx769j-launchd-sampler.patch
nx769j-irq-sampler.patch
nx769j-span-without-pan.patch
nx769j-keystore-publish.patch
nx769j-ram-block-personality.patch
nx769j-display-personality.patch
nx769j-watchdog-personality.patch
nx769j-hid-personality.patch
nx769j-watchdogd-not-fatal.patch
nx769j-user-brk-report.patch
nx769j-native-4k-page-shift.patch
nx769j-console-mute.patch
nx769j-probes.patch
nx769j-exec-swap.patch
# The 17.7.11 sources include <CodeSignature/Entitlements.h>, which only the
# Apple SDK ships; the tree carries CoreEntitlements instead.
sdk-entitlements-header-shim.patch
# xnu-10063.141.1 ships a malformed `#if (XNU_TARGET_OS_IOS && || ...)` guard.
xnu-10063-freeze-target-os-guard.patch
"""
p = D / 'patches/xnu/series'
p.write_text(device_only)

b = D / 'board.toml'
s = b.read_text()
old = 'patch_series = ["device:patches/xnu/series"]'
new = ('patch_series = ["arch:patches/xnu/series", "soc:patches/xnu/series",\n'
       '                "os:patches/xnu/series", "device:patches/xnu/series"]')
assert old in s, 'patch_series line not found'
b.write_text(s.replace(old, new, 1))
print('rewrote device series to', len(device_only.strip().splitlines()), 'lines')
print('patch_series now four sources')