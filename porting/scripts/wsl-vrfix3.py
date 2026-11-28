import pathlib
p = pathlib.Path('/root/unixnu/UniXNU-NX769J/scripts/build-verified-root.py')
s = p.read_text()
old = """        if value.startswith('-Xclang'):
            pass
        elif value == record['file']:
"""
new = """        if value == record['file']:
"""
assert s.count(old) == 1
s = s.replace(old, new)
p.write_text(s)
print('ok')