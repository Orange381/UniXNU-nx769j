#!/usr/bin/env bash
set -u
mkdir -p /root/ipsw
cd /root/ipsw || exit 1
URL=https://updates.cdn-apple.com/2025SpringFCS/fullrestores/122-77166/DCA6CFE8-90E9-4B92-880D-3DE171798E40/iPad_Pro_HFR_17.7.11_21H461_Restore.ipsw
curl -L --retry 5 --retry-delay 5 -C - -o 21H461.ipsw "$URL" 2>&1 | tail -3
echo "RC=$?"
ls -l 21H461.ipsw
sha256sum 21H461.ipsw