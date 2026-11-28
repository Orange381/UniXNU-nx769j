import pathlib
D = pathlib.Path('/root/unixnu/UniXNU-NX769J')

# 1. KeyStoreBoard.cpp: board identity for the AKS software key.
k = D / 'package/KeyStoreBoard.cpp'
s = k.read_text()
anchor = '#include <pexpert/pexpert.h>\n'
assert anchor in s and 'native_aks_device_id' not in s
s = s.replace(anchor, anchor +
              '#include <IOKit/IORegistryEntry.h>\n'
              '#include <libkern/c++/OSData.h>\n'
              '#include <string.h>\n', 1)
s += '''
// The identity AppleKeyStoreState derives its software key from. This board has
// no SEP and no hardware key, so the seed is /chosen/unique-chip-id: the
// platform seed the loader writes into the device tree, unique to this phone and
// stable across boots. drivers/SoftwareAES/NativeAES.cpp reads the same property
// for its 0x8a4 stand-in. Returning 0 makes deviceKey() fail, which is what
// happens when the payload was built without --unique-chip-id.
extern "C" size_t native_aks_device_id(uint8_t *out, size_t capacity) {
    uint64_t chip = 0;
    IORegistryEntry *chosen = IORegistryEntry::fromPath("/chosen", gIODTPlane);
    if (chosen) {
        OSData *id = OSDynamicCast(OSData, chosen->getProperty("unique-chip-id"));
        if (id && id->getLength() >= sizeof(chip)) {
            memcpy(&chip, id->getBytesNoCopy(), sizeof(chip));
        }
        chosen->release();
    }
    if (!chip || capacity < sizeof(chip)) { return 0; }
    memcpy(out, &chip, sizeof(chip));
    return sizeof(chip);
}
'''
k.write_text(s)

# 2. probes script: compile the new file.
p = D / 'scripts/build-nx769j-probes.py'
t = p.read_text()
old = "SOURCES = (DEVICE / 'package/cpu/SmpReport.cpp', DEVICE / 'package/cpu/CpuDvfs.cpp')"
assert old in t
new = ("SOURCES = (DEVICE / 'package/cpu/SmpReport.cpp', DEVICE / 'package/cpu/CpuDvfs.cpp',\n"
       "           DEVICE / 'package/cpu/PlatformHooks.cpp')")
p.write_text(t.replace(old, new, 1))
print('KeyStoreBoard.cpp += native_aks_device_id; probes sources += PlatformHooks.cpp')