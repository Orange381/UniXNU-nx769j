import pathlib, re
p = pathlib.Path('/root/unixnu/UniXNU-NX769J/package/KeyStoreBoard.cpp')
s = p.read_text()
before = s
# return status = X;  ->  status = X; return status;
def split(m):
    indent, value = m.group(1), m.group(2)
    return f'{indent}nx769j_keystore_status = {value};\n{indent}return nx769j_keystore_status;'
s, n = re.subn(r'(?m)^([ \t]*)return nx769j_keystore_status = ([^;]+);$', split, s)
print('replaced', n)
assert n == 4
p.write_text(s)
print('changed:', before != s)