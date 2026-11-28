#!/usr/bin/env bash
d=$(ls -d /var/tmp/unixnu-toolchain-* 2>/dev/null | head -1)
echo "build dir: $d"
[ -n "$d" ] && du -sh "$d"/* 2>/dev/null | head