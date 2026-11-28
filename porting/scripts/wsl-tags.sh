#!/usr/bin/env bash
B=https://ghfast.top/https://raw.githubusercontent.com/apple-oss-distributions/xnu
for t in xnu-8796.101.5 xnu-10063.121.3 xnu-10063.141.1; do
  c=$(curl -sS -o /dev/null -w '%{http_code}' --max-time 45 "$B/$t/bsd/kern/kern_memorystatus_freeze.c")
  echo "$t -> HTTP $c"
done