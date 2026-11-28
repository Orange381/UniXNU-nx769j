#!/usr/bin/env bash
C=/root/unixnu/UniXNU/out/nx769j/ipados-17.7.11-21H461/nx769j/.config
grep -c 'nx769j-gpu' "$C"
grep -o 'force_load,[^ ]*' "$C" | tail -3
ls -l "$C"
grep -n 'nx769j-gpu' /root/unixnu/UniXNU-NX769J/configs/nx769j_defconfig | head -3