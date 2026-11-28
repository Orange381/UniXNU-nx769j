import pathlib
p = pathlib.Path('/root/unixnu/UniXNU-NX769J/scripts/build-storage-bindings.py')
s = p.read_text()
old = "sys.path.insert(0, str(ROOT / 'kits/NativePrelink'))"
new = ("# The module lives in the UniXNU checkout as kits/XnuPrelink/native_prelink.py;\n"
       "# the old kits/NativePrelink name this line used no longer exists upstream.\n"
       "sys.path.insert(0, str(ROOT / 'kits/XnuPrelink'))")
assert old in s
p.write_text(s.replace(old, new, 1))
print('patched build-storage-bindings.py')