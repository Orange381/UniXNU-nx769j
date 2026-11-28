import pathlib
p = pathlib.Path('/root/unixnu/UniXNU-NX769J/package/KeyStoreBoard.cpp')
for i, line in enumerate(p.read_text().splitlines(), 1):
    if 'nx769j_keystore_status' in line:
        print(i, repr(line))