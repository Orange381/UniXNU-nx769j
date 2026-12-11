#!/usr/bin/env bash
set -u
cd /root/unixnu/UniXNU-NX769J || exit 1
git mv patches/xnu/linux-clang-auto-var-init.patch patches/xnu/obsolete/
sed -i '\|^linux-clang-auto-var-init.patch$|d' patches/xnu/series
python3 - <<'PY'
p = '/root/unixnu/UniXNU-NX769J/patches/xnu/obsolete/README.md'
s = open(p).read().rstrip('\n')
s += "\n| `linux-clang-auto-var-init.patch` | Drops `-enable-trivial-auto-var-init-zero-knowing-it-will-be-removed-from-clang` from `makedefs/MakeInc.def`. 10063 already ships only `-ftrivial-auto-var-init=zero`; the old flag is gone, so the patch is a no-op that would apply as a reversal. |\n"
open(p, 'w').write(s)
PY
echo "series 行数: $(wc -l < patches/xnu/series)"