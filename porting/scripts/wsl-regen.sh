#!/usr/bin/env bash
set -u
D=/root/unixnu/UniXNU-NX769J
S=/root/unixnu/UniXNU/out/feeds/xnu-b7545ced
rm -rf /tmp/reg; cp -a "$S" /tmp/reg; cd /tmp/reg || exit 1
rm -rf .git; git init -q; git add -A
git -c user.email=a@b -c user.name=a commit -qm base
declare -A H
while IFS= read -r line; do
  [ -z "$line" ] && continue
  case "$line" in \#*) continue;; esac
  patch -p1 --forward --batch --fuzz=3 -s -i "$D/patches/xnu/$line" || echo "PATCHFAIL $line"
  git add -A >/dev/null 2>&1
  git -c user.email=a@b -c user.name=a commit -qm "$line" >/dev/null 2>&1
  H["$line"]=$(git rev-parse HEAD)
done < "$D/patches/xnu/series"

FAILED="native-aes-personality.patch source-machine-layer.patch zzz-boot-progress.patch linux-clang-auto-var-init.patch nx769j-userland-trace.patch nx769j-launchd-sampler.patch nx769j-irq-sampler.patch nx769j-span-without-pan.patch nx769j-keystore-publish.patch nx769j-ram-block-personality.patch nx769j-display-personality.patch nx769j-watchdog-personality.patch nx769j-hid-personality.patch nx769j-watchdogd-not-fatal.patch nx769j-user-brk-report.patch nx769j-native-4k-page-shift.patch nx769j-console-mute.patch nx769j-probes.patch nx769j-exec-swap.patch"
for f in $FAILED; do
  h=${H[$f]:-}
  [ -z "$h" ] && { echo "SKIP $f"; continue; }
  git diff "$h^" "$h" > "$D/patches/xnu/$f" 2>/dev/null
  echo "== $f  $(git diff --stat "$h^" "$h" | tail -1)"
done