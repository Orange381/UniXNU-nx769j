#!/usr/bin/env bash
set -u
cd /root/unixnu/UniXNU || exit 1
echo "=== scripts touching hdiutil ==="
grep -rl "hdiutil" scripts/ 2>/dev/null | head -12
echo "=== seed/owner-data scripts in main repo ==="
ls scripts/ | grep -i "seed\|owner\|data" 
echo "=== payload.runtime keys used by payload.py ==="
grep -rn "data_seed_tool\|'tool'" scripts/unixnu/runtime.py | head -5