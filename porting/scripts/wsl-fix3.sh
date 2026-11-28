#!/usr/bin/env bash
set -eu
S=/root/unixnu/UniXNU/out/feeds/xnu-b7545ced
D=/root/unixnu/UniXNU-NX769J/patches/xnu
W=/tmp/rb2; rm -rf $W; mkdir -p $W/a $W/b
cp $S/osfmk/arm64/start.s $W/a/start.s; cp $S/osfmk/arm64/start.s $W/b/start.s
python3 - "$W/b/start.s" <<'PY'
import sys
p = sys.argv[1]; L = open(p).read().split('\n')
i = next(i for i,l in enumerate(L) if l.strip() == '#include <arm64/tunables/tunables.s>')
L[i:i] = ['#if defined(APPLE_ARM64_ARCH_FAMILY)']
j = next(i for i,l in enumerate(L) if l.strip() == '#include <arm64/tunables/tunables.s>')
L[j+1:j+1] = ['#endif']
k = next(i for i,l in enumerate(L) if l.strip() == 'APPLY_TUNABLES x12, x13, x14')
c = k
while 'Read MIDR before start of per-SoC tunables' not in L[c]:
    c -= 1
L[c:c] = ['#if defined(APPLE_ARM64_ARCH_FAMILY)']
k2 = next(i for i,l in enumerate(L) if l.strip() == 'APPLY_TUNABLES x12, x13, x14')
L[k2+1:k2+1] = ['#endif']
open(p,'w').write('\n'.join(L))
PY
cp $S/osfmk/conf/files.arm64 $W/a/files.arm64; cp $S/osfmk/conf/files.arm64 $W/b/files.arm64
python3 - "$W/b/files.arm64" <<'PY'
import sys, re
p = sys.argv[1]; out=[]
for l in open(p).read().split('\n'):
    if re.match(r'^osfmk/arm64/amcc_rorgn_(ppl|ppl_amcc|ppl_ctrr3|common)\.c\s', l) and 'apple_amcc' not in l:
        l = l.rstrip() + ' apple_amcc'
    out.append(l)
open(p,'w').write('\n'.join(out))
PY
cd $W
{ echo "diff --git a/osfmk/arm64/start.s b/osfmk/arm64/start.s"
  diff -u --label a/osfmk/arm64/start.s --label b/osfmk/arm64/start.s a/start.s b/start.s || true; } > $D/apple-only-cpu-tunables.patch
awk '/^diff --git a\/osfmk\/conf\/files\.arm64/{exit} {print}' $D/source-machine-layer.patch > $W/sml.head
{ cat $W/sml.head
  echo "diff --git a/osfmk/conf/files.arm64 b/osfmk/conf/files.arm64"
  diff -u --label a/osfmk/conf/files.arm64 --label b/osfmk/conf/files.arm64 a/files.arm64 b/files.arm64 || true; } > $W/sml.new
cp $W/sml.new $D/source-machine-layer.patch
echo "OK 两个补丁已重锚"
echo
echo "===== linux-clang-auto-var-init.patch 全文 ====="
cat $D/linux-clang-auto-var-init.patch
echo
echo "===== MakeInc.def 里是否已有这些内容 ====="
grep -n "auto-var-init\|ftrivial\|var-init" $S/makedefs/MakeInc.def | head -10