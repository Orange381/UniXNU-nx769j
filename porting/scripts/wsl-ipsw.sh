#!/usr/bin/env bash
set -u
echo "=== ipsw files ==="
find /root/unixnu -maxdepth 4 -iname "*.ipsw" -o -maxdepth 4 -iname "*.dmg" 2>/dev/null | head
du -sh /root/unixnu/UniXNU/.cache 2>/dev/null
ls -l /root/unixnu/UniXNU/.cache 2>/dev/null | head
echo "=== any big files ==="
find /root/unixnu -maxdepth 3 -type f -size +500M 2>/dev/null | head