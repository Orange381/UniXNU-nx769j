#!/usr/bin/env python3
"""Drop reviewed prelink sites whose native symbol this port does not build.

The 24A446 reviewed-site table names `_unixnu_kernel_stack_shift`, which comes
from UniXNU's 16K->4K PAGE_SHIFT rewrite. NX769J's 27 tree does not carry that
rewrite, so the site cannot be applied; removing it is better than failing the
whole prelink stage.
"""
import json
import sys

MISSING = ('_unixnu_kernel_stack_shift',)

for name in sys.argv[1:]:
    with open(name) as handle:
        data = json.load(handle)
    sites = data.get('sites', [])
    keep = [s for s in sites if s.get('native_symbol') not in MISSING]
    if len(keep) != len(sites):
        data['sites'] = keep
        with open(name, 'w') as handle:
            json.dump(data, handle, indent=2, sort_keys=True)
            handle.write('\n')
    print(f'{name}: sites {len(sites)} -> {len(keep)}')
