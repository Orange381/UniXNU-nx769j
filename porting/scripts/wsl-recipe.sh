#!/usr/bin/env bash
T=/root/unixnu/UniXNU/out/nx769j/ipados-17.7.11-21H461/nx769j/tree
R=$T/build/xnu/ios-obj/DEVELOPMENT_ARM64_BCM2837/osfmk/DEVELOPMENT/prng_random.o.json
python3 - "$R" <<'PY'
import json,sys
r=json.load(open(sys.argv[1]).read().strip().rstrip(','))
print('file:', r['file'])
a=r['arguments']
print('lang flags:', [x for x in a if x.startswith('-std') or x=='-x' or x in ('c','c++')])
print('cmd head:', ' '.join(a[:6]))
print('总参数:', len(a))
PY