#!/usr/bin/env bash
ROOT=/root/unixnu
for d in UniXNU UniXNU-sm8550-common UniXNU-NX769J; do
  if [ -d "$ROOT/$d" ]; then
    sz=$(du -sm "$ROOT/$d" 2>/dev/null | cut -f1)
    if [ -d "$ROOT/$d/.git" ]; then st=cloned; else st=cloning; fi
    printf '%-24s %5s MB  %s\n' "$d" "$sz" "$st"
  else
    printf '%-24s ---\n' "$d"
  fi
done
df -h / | tail -1