#!/usr/bin/env bash
set -u
cd /root/unixnu/UniXNU || exit 1
echo "=== ipsw url from profile ==="
grep -n "url\|product\|chip_id" profiles/os/ipados-17.7.11-21H461/profile.toml | head -6
echo "=== payload.runtime examples ==="
grep -rn "payload.runtime" --include="*.toml" . | head -5
echo "=== one example block ==="
f=$(grep -rln "payload\.runtime" --include="*.toml" . | head -1); echo "$f"; [ -n "$f" ] && grep -n "\[payload.runtime\]" -A14 "$f"