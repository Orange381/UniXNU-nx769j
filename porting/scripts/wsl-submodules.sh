#!/usr/bin/env bash
set -u
# 让 git 默认走 ghfast 镜像（GitHub 直连大文件会在 5MB 左右断流）
git config --global url."https://ghfast.top/https://github.com/".insteadOf "https://github.com/"
echo "insteadOf set:"; git config --global --get-regexp insteadOf
cd /root/unixnu/UniXNU || exit 1
echo
echo "== 拉取 submodule =="
s=$(date +%s)
git submodule update --init --recursive --depth 1 2>&1 | tail -5
e=$(date +%s)
echo "submodules 用时 $((e-s))s"
echo
echo "== submodule 状态 =="
git submodule status | head -30