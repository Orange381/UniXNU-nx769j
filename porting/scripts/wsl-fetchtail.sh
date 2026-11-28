#!/usr/bin/env bash
echo "== fetch.log 末尾 =="
tail -12 /root/unixnu/fetch.log 2>/dev/null || echo "(还没日志)"
echo
echo "== out/feeds 大小 =="
du -sh /root/unixnu/UniXNU/out/feeds/* 2>/dev/null | sort -h | tail -12