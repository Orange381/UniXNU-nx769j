import pathlib
D = pathlib.Path('/root/unixnu/UniXNU-NX769J/patches/xnu')
series = D / 'series'
s = series.read_text()
old = ('# xnu-10063.141.1 ships a malformed `#if (XNU_TARGET_OS_IOS && || ...)` guard.\n'
       'xnu-10063-freeze-target-os-guard.patch\n')
assert old in s
s = s.replace(old, '')
s = s.replace('sdk-entitlements-header-shim.patch\n',
              'sdk-entitlements-header-shim.patch\n'
              '# The malformed `#if (XNU_TARGET_OS_IOS && || ...)` guard in\n'
              '# bsd/kern/kern_memorystatus_freeze.c is already fixed upstream by\n'
              '# arch:patches/xnu/published-freezer-condition.patch, so the local copy was dropped.\n')
series.write_text(s)
(D / 'xnu-10063-freeze-target-os-guard.patch').unlink()
print('series now', len([l for l in s.splitlines() if l and not l.startswith('#')]), 'patches')