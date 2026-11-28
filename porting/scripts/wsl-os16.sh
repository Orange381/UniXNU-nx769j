#!/usr/bin/env bash
D=/root/unixnu/UniXNU-NX769J/os-profiles/ios-16.5-20F66
echo "=== 16.5 profile patches 树 ==="
find "$D/patches" -maxdepth 2 | head -30
echo "=== series ==="
cat "$D/patches/xnu/series" 2>/dev/null | head -20
echo "=== 哪个补丁含这三个符号 ==="
grep -rln 'native_aks_device_id\|ml_static_mfree_prepare\|arm64_platform_sleep_hook' "$D" 2>/dev/null | head