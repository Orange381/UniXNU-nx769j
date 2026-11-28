#!/usr/bin/env bash
# 安装 UniXNU 的 Linux 内核编译工具链（官方脚本，含按 XNU 需要打补丁的 clang）
set -u
export DEBIAN_FRONTEND=noninteractive
cd /root/unixnu/UniXNU || exit 1

echo "== 1. 补装缺失依赖 =="
apt-get install -y --no-install-recommends tcsh unifdef zlib1g-dev uuid-dev libbsd-dev llvm-dev libclang-dev 2>&1 | tail -3

echo "== 2. 开始构建工具链（这一步最慢，官方说构建 clang 占大头）=="
date
python3 scripts/linux/setup-toolchain.py -j 6 2>&1 | tail -40
rc=$?
date
echo "setup-toolchain exit=$rc"
echo
echo "== 3. 自检 =="
python3 scripts/linux/setup-toolchain.py --check 2>&1 | tail -30