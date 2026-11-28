#!/usr/bin/env bash
cd /root/unixnu/UniXNU-NX769J || exit 1
echo "== git status（补丁目录）=="
git --no-pager diff --stat -- patches/xnu/ | tail -25
echo
echo "== 重新生成的每个补丁包含哪些文件 =="
for f in native-aes-personality source-machine-layer zzz-boot-progress linux-clang-auto-var-init nx769j-exec-swap nx769j-span-without-pan nx769j-launchd-sampler; do
  echo "--- $f.patch"
  grep '^diff --git' patches/xnu/$f.patch | sed 's/^diff --git //' | head -8
done