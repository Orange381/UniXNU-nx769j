import pathlib
p = pathlib.Path('/root/unixnu/UniXNU-NX769J/board.toml')
s = p.read_text()

old_note = """# build-mockfs-fixture.py is deliberately absent. It compiles an offline test
# fixture, and the kernel only force-loads it when MOCKFS_MODE is 1
# (build-xnu-4k-baseline.sh reads MOCKFS_MODE from XNU_SOURCE_MOCKFS). This
# board leaves CONFIG_XNU_SOURCE_MOCKFS unset, so the archive is never a link
# input and building it only adds a stage that can fail. Add it back, and turn
# CONFIG_XNU_SOURCE_MOCKFS on, together.
"""
new_note = """# build-mockfs-fixture.py is back. The 16.5 profile left CONFIG_XNU_SOURCE_MOCKFS
# unset, so the kernel never force-loaded the fixture and this list dropped the
# stage. The 17.7.11 profile sets it (os:configs/ipados.config), so
# build-xnu-4k-baseline.sh now requires build/mockfs-fixture/libmockfs_fixture.a
# and aborts at "test -f $MOCKFS_ARCHIVE" without it. The two must move together.
"""
assert old_note in s
s = s.replace(old_note, new_note, 1)

anchor = '  "build-storage-bindings.py",\n'
add = '  "build-mockfs-fixture.py",\n'
assert anchor in s
s = s.replace(anchor, add + anchor, 1)
p.write_text(s)
print('ok')