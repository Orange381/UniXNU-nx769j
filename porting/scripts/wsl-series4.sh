#!/usr/bin/env bash
U=/root/unixnu/UniXNU
D=/root/unixnu/UniXNU-NX769J
S=/root/unixnu/UniXNU-sm8550-common
for f in "$U/profiles/arch/arm64/patches/xnu/series" "$S/patches/xnu/series" "$U/profiles/os/ipados-17.7.11-21H461/patches/series" "$U/profiles/os/ipados-17.7.11-21H461/patches/xnu/series"; do
  if [ -f "$f" ]; then echo "=== $f ($(grep -cve '^\s*$' -e '^#' "$f") 行) ==="; cat "$f"; echo; fi
done
echo "=== os profile patches 目录 ==="
find "$U/profiles/os/ipados-17.7.11-21H461/patches" -maxdepth 2 | head -20