import pathlib
p = pathlib.Path('/root/unixnu/UniXNU-NX769J/board.toml')
s = p.read_text()
anchor = '  "build-storage-bindings.py",\n'
add = ('  # The 17.7.11 OS profile sets CONFIG_XNU_SOURCE_MOCKFS=y, so the kernel force-loads the\n'
       '  # mockfs fixture archive; the 16.5 profile left it unset and this list had dropped it.\n'
       '  "build-mockfs-fixture.py",\n')
assert anchor in s and 'build-mockfs-fixture.py' not in s
p.write_text(s.replace(anchor, add + anchor, 1))
print('board.toml: added build-mockfs-fixture.py')