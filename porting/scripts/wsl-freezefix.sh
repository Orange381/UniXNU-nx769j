#!/usr/bin/env bash
set -e
D=/root/unixnu/UniXNU-NX769J
S=/root/unixnu/UniXNU/out/feeds/xnu-b7545ced
F=bsd/kern/kern_memorystatus_freeze.c

rm -rf /tmp/pg && mkdir -p /tmp/pg/a/bsd/kern /tmp/pg/b/bsd/kern
cp "$S/$F" /tmp/pg/a/$F
cp "$S/$F" /tmp/pg/b/$F

python3 - <<'PY'
p='/tmp/pg/b/bsd/kern/kern_memorystatus_freeze.c'
s=open(p).read()
bad='#if (XNU_TARGET_OS_IOS && || XNU_TARGET_OS_WATCH'
good='#if (XNU_TARGET_OS_IOS || XNU_TARGET_OS_WATCH)'
assert s.count(bad)==1, s.count(bad)
open(p,'w').write(s.replace(bad,good))
PY

cd /tmp/pg
{ echo "Fix the malformed target-OS guard in kern_memorystatus_freeze.c."
  echo
  echo "The public xnu-10063.141.1 source ships"
  echo '  #if (XNU_TARGET_OS_IOS && || XNU_TARGET_OS_WATCH'
  echo "which is not a valid preprocessor expression (a stray && and a missing"
  echo "closing paren), so the freeze code stops the build on every target."
  echo "This restores the intended iOS || watchOS guard."
  echo
  diff -u a/$F b/$F | sed -e "s|^--- a/|--- a/|" -e "s|^+++ b/|+++ b/|"
} > "$D/patches/xnu/xnu-10063-freeze-target-os-guard.patch"

echo "== 新补丁 =="
cat "$D/patches/xnu/xnu-10063-freeze-target-os-guard.patch"
echo "sdk-entitlements-header-shim.patch 之后追加" >/dev/null
grep -qx "xnu-10063-freeze-target-os-guard.patch" "$D/patches/xnu/series" || echo "xnu-10063-freeze-target-os-guard.patch" >> "$D/patches/xnu/series"
echo "series 行数: $(wc -l < "$D/patches/xnu/series")"

echo "== git apply 累积复核 =="
rm -rf /tmp/ga && cp -a "$S" /tmp/ga && cd /tmp/ga && rm -rf .git && git init -q . && git add -A && git -c user.email=a@b -c user.name=a commit -qm base
ok=0; bad=0; : > /tmp/ga-result.txt
while IFS= read -r line; do
  [ -z "$line" ] && continue
  case "$line" in \#*) continue;; esac
  f="$D/patches/xnu/$line"
  if git apply --whitespace=nowarn "$f" 2>/tmp/ga-err.txt; then ok=$((ok+1)); else bad=$((bad+1)); echo "FAIL $line" >> /tmp/ga-result.txt; sed -n '1,3p' /tmp/ga-err.txt >> /tmp/ga-result.txt; fi
done < "$D/patches/xnu/series"
echo "git apply: OK=$ok FAIL=$bad"
cat /tmp/ga-result.txt
echo "== 复核后该行 =="
sed -n '136p' /tmp/ga/$F