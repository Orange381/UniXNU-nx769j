import pathlib
p = pathlib.Path('/root/unixnu/UniXNU-NX769J/board.toml')
s = p.read_text()
old = '  "build-nx769j-gpu.py",\n'
new = ('  # DEFERRED (17.7.11 bring-up): needs .cache/gpu-firmware from the stock vendor partition, which\n'
       '  # cannot be read until the phone is attached. Re-enable once `collect-step1.ps1 -IncludeRawPartitions`\n'
       '  # has produced vendor_boot.img and the vendor partition is dumped. First boot renders on the CPU.\n'
       '  # "build-nx769j-gpu.py",\n')
assert old in s and '"build-nx769j-gpu.py"' in s
p.write_text(s.replace(old, new, 1))
print('board.toml: gpu archive deferred')