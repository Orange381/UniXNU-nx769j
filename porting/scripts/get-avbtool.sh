#!/bin/bash
set -u
cd /root || exit 1
urls=(
  "https://ghfast.top/https://raw.githubusercontent.com/aosp-mirror/platform_external_avb/main/avbtool.py"
  "https://raw.githubusercontent.com/aosp-mirror/platform_external_avb/main/avbtool.py"
  "https://ghfast.top/https://raw.githubusercontent.com/LineageOS/android_external_avb/lineage-21.0/avbtool.py"
)
for u in "${urls[@]}"; do
  echo "TRY: $u"
  if curl -fsSL --max-time 60 -o avbtool.py "$u"; then
    echo "OK: $u"
    break
  fi
done
ls -l /root/avbtool.py 2>/dev/null || echo "MISSING"
python3 /root/avbtool.py version 2>&1 | head -3
