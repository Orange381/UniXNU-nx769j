import pathlib, subprocess
D = pathlib.Path('/root/unixnu/UniXNU-NX769J/scripts')
old = "'-Wno-deprecated-enum-enum-conversion',"
new = "'-Wno-deprecated-enum-enum-conversion', '-Wno-deprecated-anon-enum-enum-conversion',"
for name in ('build-nx769j-display.py', 'build-nx769j-gpu.py', 'build-nx769j-input.py',
             'build-nx769j-keystore.py', 'build-nx769j-probes.py'):
    p = D / name
    s = p.read_text()
    if old not in s:
        print('skip (no anchor):', name); continue
    if 'deprecated-anon-enum' in s:
        print('already:', name); continue
    s = s.replace(old, new, 1)
    p.write_text(s)
    print('patched:', name)