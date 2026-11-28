#!/usr/bin/env bash
echo "== 构建进程 =="
ps -eo pid,etime,pcpu,rss,comm --sort=-pcpu | grep -E "clang|cmake|ninja|python3|cc1plus" | grep -v grep | head -12
echo
echo "== 负载 =="
uptime
free -m | head -2
echo
echo "== /opt/unixnu-linux 大小 =="
du -sh /opt/unixnu-linux 2>/dev/null || echo "(还没创建)"
ls /opt/unixnu-linux 2>/dev/null