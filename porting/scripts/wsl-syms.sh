#!/usr/bin/env bash
T=/root/unixnu/UniXNU/out/nx769j/ipados-17.7.11-21H461/nx769j/tree
for s in arm64_platform_sleep_hook ml_static_mfree_prepare native_aks_device_id nx769j_gpu_start nx769j_gpu_report; do
  echo "=== $s ==="
  grep -rn "$s" "$T/.cache/xnu-work" 2>/dev/null | grep -v '\.o:' | head -6
done