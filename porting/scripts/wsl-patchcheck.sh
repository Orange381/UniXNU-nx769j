#!/usr/bin/env bash
# 只读预演：在临时副本里按顺序打 81 个 device 补丁，统计能打/不能打。
# 真实源码树 out/feeds/xnu-* 不做任何修改。
set -u
DEV=/root/unixnu/UniXNU-NX769J
SRC=/root/unixnu/UniXNU/out/feeds/xnu-b7545ced
WORK=/tmp/xnu-check
OUT=/root/unixnu/patchcheck.tsv

rm -rf "$WORK"
cp -a "$SRC" "$WORK" || exit 1
rm -rf "$WORK/.git"

: > "$OUT"
ok=0; fail=0; skip=0
cd "$WORK" || exit 1
while IFS= read -r line; do
  p=$(echo "$line" | sed 's/[[:space:]]*$//')
  [ -z "$p" ] && continue
  case "$p" in \#*) continue;; esac
  f="$DEV/patches/xnu/$p"
  if [ ! -f "$f" ]; then printf 'MISSING\t%s\n' "$p" >> "$OUT"; fail=$((fail+1)); continue; fi
  out=$(patch -p1 --forward --batch --no-backup-if-mismatch -i "$f" 2>&1); rc=$?
  if [ $rc -eq 0 ]; then
    printf 'OK\t%s\n' "$p" >> "$OUT"; ok=$((ok+1))
  elif echo "$out" | grep -qi "Reversed (or previously applied)"; then
    printf 'ALREADY\t%s\n' "$p" >> "$OUT"; skip=$((skip+1))
  else
    printf 'FAIL\t%s\n' "$p" >> "$OUT"; fail=$((fail+1))
  fi
done < "$DEV/patches/xnu/series"

echo "== 结果 =="
echo "OK=$ok  ALREADY=$skip  FAIL=$fail  合计=$((ok+skip+fail))"
echo
echo "== 失败的补丁 =="
awk -F'\t' '$1=="FAIL"{print $2}' "$OUT"
echo
echo "== 成功但需要确认的（前 10）=="
awk -F'\t' '$1=="OK"{print $2}' "$OUT" | head -10
rm -rf "$WORK"