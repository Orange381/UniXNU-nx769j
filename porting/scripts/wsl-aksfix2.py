import pathlib, re
p = pathlib.Path('/root/unixnu/UniXNU-NX769J/package/KeyStoreBoard.cpp')
s = p.read_text()

old60 = '    if (!native_aks_state_enabled()) return nx769j_keystore_status = kIOReturnNotPermitted;'
new60 = ('    if (!native_aks_state_enabled()) {\n'
         '        nx769j_keystore_status = kIOReturnNotPermitted;\n'
         '        return nx769j_keystore_status;\n'
         '    }')
assert s.count(old60) == 1
s = s.replace(old60, new60)

def split(m):
    indent, value = m.group(1), m.group(2)
    return f'{indent}nx769j_keystore_status = {value};\n{indent}return nx769j_keystore_status;'

s, n = re.subn(r'(?m)^([ \t]*)return nx769j_keystore_status = ([^;]+);$', split, s)
print('rewrote plain returns:', n)
assert n == 3
p.write_text(s)