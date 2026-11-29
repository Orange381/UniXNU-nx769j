#!/usr/bin/env python3
"""Remove --fileset-reference from the OS profile so prelink does not look for
a release fileset reference this port never builds."""
import pathlib
import re
import sys

for name in sys.argv[1:]:
    path = pathlib.Path(name)
    text = path.read_text()
    new = re.sub(r'"--fileset-reference"\s*,\s*"[^"]*"\s*,?\s*', '', text)
    new = re.sub(r',\s*]', ']', new)
    path.write_text(new)
    print(f'{name}: fileset-reference removed: {"--fileset-reference" not in new}')
