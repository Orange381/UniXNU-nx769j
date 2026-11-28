import pathlib
k = pathlib.Path('/root/unixnu/UniXNU-NX769J/package/KeyStoreBoard.cpp')
s = k.read_text()
old = '#include <IOKit/IORegistryEntry.h>\n'
assert old in s
s = s.replace(old, '#include <IOKit/IODeviceTreeSupport.h>\n' + old, 1)
k.write_text(s)
print('added IODeviceTreeSupport.h (gIODTPlane)')