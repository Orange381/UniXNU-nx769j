#!/usr/bin/env bash
set -u
cd /root/unixnu/UniXNU || exit 1
echo "== unixnu fetch 开始 $(date +%H:%M:%S) =="
./unixnu fetch 2>&1 | tee /root/unixnu/fetch.log | tail -25
rc=${PIPESTATUS[0]}
echo "== fetch exit=$rc  $(date +%H:%M:%S) =="
echo
echo "== 抓取结果 =="
du -sh /root/unixnu/UniXNU/out/feeds/* 2>/dev/null | sort -h | tail -15