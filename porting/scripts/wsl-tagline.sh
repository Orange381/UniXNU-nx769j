#!/usr/bin/env bash
B=https://ghfast.top/https://raw.githubusercontent.com/apple-oss-distributions/xnu
echo "== 8796 第 120-145 行 =="
curl -sS --max-time 45 "$B/xnu-8796.101.5/bsd/kern/kern_memorystatus_freeze.c" | sed -n '120,145p' | cat -n