#!/usr/bin/env bash
for s in arm64_platform_sleep_hook ml_static_mfree_prepare native_aks_device_id; do
  echo "=== $s 的定义者 ==="
  grep -rln "$s" /root/unixnu/UniXNU/patches /root/unixnu/UniXNU-NX769J/patches /root/unixnu/UniXNU-sm8550-common/patches 2>/dev/null | head
  grep -rn "$s" /root/unixnu/UniXNU/drivers /root/unixnu/UniXNU/kits 2>/dev/null | head -4
done