import pathlib
D = pathlib.Path('/root/unixnu/UniXNU-NX769J/scripts')
old = "'-Wno-deprecated-anon-enum-enum-conversion',"
new = "'-Wno-deprecated-anon-enum-enum-conversion', '-Wno-deprecated-volatile',"
for name in ('build-nx769j-display.py', 'build-nx769j-gpu.py', 'build-nx769j-input.py',
             'build-nx769j-keystore.py', 'build-nx769j-probes.py'):
    p = D / name
    s = p.read_text()
    if 'deprecated-volatile' in s:
        print('already:', name); continue
    assert old in s, name
    p.write_text(s.replace(old, new, 1))
    print('patched:', name)