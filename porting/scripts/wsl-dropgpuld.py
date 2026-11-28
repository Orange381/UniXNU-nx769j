import pathlib
p = pathlib.Path('/root/unixnu/UniXNU-NX769J/configs/nx769j_defconfig')
s = p.read_text()
needle = ' -Wl,-force_load,{tree}/build/nx769j-gpu/libNX769JGpu.a'
assert needle in s
s = s.replace(needle, '', 1)
p.write_text(s)
print('defconfig: dropped GPU archive from EXTRA_LD_ARCHIVES')