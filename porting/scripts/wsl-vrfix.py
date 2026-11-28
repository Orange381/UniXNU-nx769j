import subprocess, pathlib
p = pathlib.Path('/root/unixnu/UniXNU-NX769J/scripts/build-verified-root.py')
src = p.read_text()

TYPEDEF = '/* VerifiedBlockPolicy.h declares only `struct NativeVerifiedBlockPolicy`, with no\n * typedef, while the table below is C++ and names the type unqualified. Forward\n * declaring the typedef here keeps the pod header untouched. */\ntypedef struct NativeVerifiedBlockPolicy NativeVerifiedBlockPolicy;\n'

# 1) empty-policy template
old1 = '''#include "verified_root.h"
#include "VerifiedBlockPolicy.h"

/* extern is required here'''
new1 = '''#include "verified_root.h"
''' + TYPEDEF + '''#include "VerifiedBlockPolicy.h"

/* extern is required here'''
assert src.count(old1) == 1
src = src.replace(old1, new1)

# 2) real-policy generator
old2 = """             '#include "verified_root.h"', '#include "VerifiedBlockPolicy.h"', '',"""
new2 = """             '#include "verified_root.h"',
             *TYPEDEF_SOURCE.splitlines(), '#include "VerifiedBlockPolicy.h"', '',"""
assert src.count(old2) == 1
src = src.replace(old2, new2)

# 3) module-level constant for the generated form
anchor = "EMPTY_POLICY_SOURCE = '''"
assert src.count(anchor) == 1
src = src.replace(anchor, "TYPEDEF_SOURCE = '" + TYPEDEF.replace("\n", "\\n").replace("'", "\\'") + "'\n\n" + anchor)

p.write_text(src)
print(subprocess.run(['diff', '-u', '/dev/stdin', str(p)], input='', text=True, capture_output=True).stdout[:0])
print('patched:', p)