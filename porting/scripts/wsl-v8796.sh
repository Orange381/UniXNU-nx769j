#!/usr/bin/env bash
for tag in xnu-8796.101.5 xnu-10063.121.3; do
  echo "== $tag =="
  curl -sS --max-time 40 "https://ghfast.top/https://raw.githubusercontent.com/apple-oss-distributions/xnu/$tag/bsd/kern/kern_memorystatus_freeze.c" \
    | grep -n "XNU_TARGET_OS_IOS &&\|XNU_TARGET_OS_IOS ||" | head -3
done