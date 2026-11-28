#!/usr/bin/env bash
D=/root/unixnu/UniXNU-NX769J
for s in arm64_platform_sleep_hook ml_static_mfree_prepare native_aks_device_id; do
  echo "=== $s in package/ ==="
  grep -rn "$s" "$D/package" 2>/dev/null | head -5
done
echo "=== KeyStoreBoard 里的导出 ==="
grep -n 'extern "C"\|^size_t\|^static' "$D/package/KeyStoreBoard.cpp" | head -20