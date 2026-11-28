#!/usr/bin/env bash
# 用 git apply 逐个顺序试打（比 patch --fuzz 严格，和 unixnu 构建一致）
D=/root/unixnu/UniXNU-NX769J
S=/root/unixnu/UniXNU/out/feeds/xnu-b7545ced
rm -rf /tmp/ga && cp -a "$S" /tmp/ga && cd /tmp/ga && rm -rf .git && git init -q . && git add -A && git -c user.email=a@b -c user.name=a commit -qm base
ok=0; bad=0
: > /tmp/ga-result.txt
while IFS= read -r line; do
  [ -z "$line" ] && continue
  case "$line" in \#*) continue;; esac
  f="$D/patches/xnu/$line"
  [ -f "$f" ] || { echo "MISSING $line" >> /tmp/ga-result.txt; bad=$((bad+1)); continue; }
  if git apply --whitespace=nowarn "$f" 2>/tmp/ga-err.txt; then
    ok=$((ok+1))
  else
    bad=$((bad+1))
    echo "FAIL $line" >> /tmp/ga-result.txt
    sed -n '1,3p' /tmp/ga-err.txt >> /tmp/ga-result.txt
  fi
done < "$D/patches/xnu/series"
echo "git apply: OK=$ok FAIL=$bad"
echo "== 失败明细 =="
cat /tmp/ga-result.txt