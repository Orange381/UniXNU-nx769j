#!/usr/bin/env bash
# Canonical nx769j image build for the iOS 16.5 (20F66) route.
#
# Why this script exists: `unixnu build payload` has no hook for the AMFI
# ApplePMGRNub bypass, so the one-time byte patch that
# scripts/patch-amfi-no-pmgr.py applies was silently lost on every kernel
# rebuild (symptom: "AMFI: No PMGR?" panic 30 s into boot). Keeping the order
# below in one place makes the patch and the kernel arguments part of every
# build instead of a manual step.
#
# Usage:  bash porting/scripts/build-images.sh [--skip-kernel]
set -euo pipefail

ROOT=/root/unixnu
TREE=$ROOT/UniXNU
DEV=$TREE/../UniXNU-NX769J
UEFI=$ROOT/uefi-sheng
O=$TREE/out/nx769j/ios-16.5-20F66/nx769j
STOCK=/mnt/d/9pios/stock/vendor_boot.img
IPSW=/root/ipsw/20F66.ipsw
TRUST=/root/ipsw/20F66/bundle-nx.trustcache
DATA=${NX_DATA:-}
OUT=/mnt/d/9pios/porting/out

# GPU addon: set NX_GPU_ARTIFACT to the macOS CI zip (nx769j-gpu-user.zip). The
# userland is packed into an NGPUADD2 addon, its CDHashes are appended to a copy
# of the owner trust bundle, and the payload carries both so the kernel can
# publish them to /private/var/ngpu at boot (boot-arg sheng-gpu-addon=1).
GPU_ZIP=${NX_GPU_ARTIFACT:-}
TRUST_USE=$TRUST
ADDON_ARG=
if [ -n "$GPU_ZIP" ]; then
  GPU_TRUST=${NX_GPU_TRUST:-/root/ipsw/20F66/bundle-nx-gpu.trustcache}
  GPU_ADDON=${NX_GPU_ADDON:-$O/payload/gpu-addon.img}
  rm -rf /root/gpuart /root/gpu-user-out
  mkdir -p /root/gpuart /root/gpu-user-out "$DEV/.cache/gpu-user"
  unzip -q -o "$GPU_ZIP" -d /root/gpuart
  BUNDLE=$(find /root/gpuart -type d -name NativeAdrenoMetal.bundle | head -1)
  [ -n "$BUNDLE" ] || { echo "no NativeAdrenoMetal.bundle inside $GPU_ZIP" >&2; exit 1; }
  SRC=$(dirname "$BUNDLE")
  cp -a "$SRC/." /root/gpu-user-out/
  rm -rf "$DEV/.cache/gpu-user/out"
  ln -sfn /root/gpu-user-out "$DEV/.cache/gpu-user/out"
  GPU_CLIENTS=${NX_GPU_CLIENTS:-backboardd,SBRendererService,PosterBoard,iconservicesagent,Preferences,MobileSlideShow,vktest,mtltest}
  python3 "$DEV/scripts/make-nx769j-gpu-addon.py" "$TRUST" "$GPU_ADDON" "$GPU_TRUST" --clients "$GPU_CLIENTS"
  TRUST_USE=$GPU_TRUST
  ADDON_ARG="--gpu-addon $GPU_ADDON"
fi

cd "$TREE"
export CCACHE="python3 $DEV/scripts/compile-records.py"

if [ "${1:-}" != "--skip-kernel" ]; then
  ./unixnu build kernel -D ../UniXNU-NX769J -j 8 --ipsw "$IPSW" 2>&1 | tail -2
fi

# 1. AMFI: skip the ApplePMGRNub lookup (this platform has RPMh/AOSS only).
python3 "$DEV/scripts/patch-amfi-no-pmgr.py" "$O/kernel/kernel.macho" | tail -1 || true

# 2. Payload volume with the 16.5 static trust cache in collection format.
./unixnu build payload -D ../UniXNU-NX769J --uefi "$UEFI" -j 8 \
  --unique-chip-id 0xE90FC445 --owner-trust-cache "$TRUST_USE" $ADDON_ARG ${DATA:+--data-ramdisk "$DATA"} 2>&1 | tail -1

# 3. Boot arguments: the payload checker refuses native-ufs-root without a
#    PMGR driver, and this board has none, so the argument list is written
#    into the built volume by hand.
rm -f /tmp/unixnu.toml
mcopy -n -i "$O/payload/payload.img" ::/EFI/UniXNU/unixnu.toml /tmp/unixnu.toml
python3 - "$@" <<'PY'
import os, pathlib, re
p = pathlib.Path('/tmp/unixnu.toml')
t = p.read_text()
args = ('native-ufs-root=1 launchd_unsecure_cache=1 sheng-aks=1 '
        'sheng-smp=1 armcpu-spi-ipi=1 '
        'allow-root-hash-mismatch=1 ssv-seal-broken=1 sheng-no-lc=1 '
        'nx769j_canvas=fill')
# Bring-up switches are opt-in per build so the stable baseline stays byte-identical.
args = (args + ' ' + os.environ.get('NX_EXTRA_ARGS', '')).strip()
t2, n = re.subn(r'args = "[^"]*"', 'args = "%s"' % args, t)
print('args: rewritten %d line(s)' % n)
p.write_text(t2)
PY
mcopy -o -n -i "$O/payload/payload.img" /tmp/unixnu.toml ::/EFI/UniXNU/unixnu.toml

# 4. vendor_boot carries the payload as its vendor ramdisk (the ABL ignores the
#    boot image ramdisk and publishes vendor_boot's as /chosen initrd), and the
#    boot image carries the firmware in its ramdisk slot.
./unixnu vendor_boot -D ../UniXNU-NX769J --uefi "$UEFI" --stock "$STOCK" \
  --ramdisk "$O/payload/payload.img" -o "$O/boot/vendor_boot.img" 2>&1 | tail -1
./unixnu bootimg -D ../UniXNU-NX769J --uefi "$UEFI" \
  --dtb "$O/device-tree/hardware.dtb" --ramdisk "$O/payload/payload.img" 2>&1 | tail -1

cp -f "$O/boot/boot.img" "$O/boot/vendor_boot.img" "$OUT/"
sha256sum "$OUT/boot.img" "$OUT/vendor_boot.img" | cut -c1-16
