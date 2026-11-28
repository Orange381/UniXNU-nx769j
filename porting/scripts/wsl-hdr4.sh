#!/usr/bin/env bash
echo "== 找 build-xnu-4k-baseline.sh =="
find /root/unixnu -name 'build-xnu-4k-baseline.sh' -not -path '*/.git/*' 2>/dev/null
F=$(find /root/unixnu -name 'build-xnu-4k-baseline.sh' -not -path '*/.git/*' 2>/dev/null | head -1)
echo "FILE=$F"
echo "== 里面与 SDK/include 有关 =="
grep -n "SDKROOT\|include\|CoreEntitlements\|CodeSignature\|SDK" "$F" | head -40