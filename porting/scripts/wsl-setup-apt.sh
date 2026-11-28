#!/usr/bin/env bash
# 把 Ubuntu 24.04 的 apt 源换成华为云镜像（实测 7.6 MB/s），并安装 UniXNU 构建所需的基础工具。
# 只在 WSL 发行版 UniXNU 内部执行，不改 Windows 侧任何东西。
set -euo pipefail

echo "== 1. 备份并写入华为云源 (deb822) =="
if [ -f /etc/apt/sources.list.d/ubuntu.sources ]; then
  [ -f /etc/apt/sources.list.d/ubuntu.sources.orig ] || \
    cp /etc/apt/sources.list.d/ubuntu.sources /etc/apt/sources.list.d/ubuntu.sources.orig
fi

cat > /etc/apt/sources.list.d/ubuntu.sources <<'EOF'
Types: deb
URIs: http://mirrors.huaweicloud.com/ubuntu/
Suites: noble noble-updates noble-backports
Components: main restricted universe multiverse
Signed-By: /usr/share/keyrings/ubuntu-archive-keyring.gpg

Types: deb
URIs: http://mirrors.huaweicloud.com/ubuntu/
Suites: noble-security
Components: main restricted universe multiverse
Signed-By: /usr/share/keyrings/ubuntu-archive-keyring.gpg
EOF

echo "== 2. apt update =="
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq

echo "== 3. 安装基础工具 =="
apt-get install -y --no-install-recommends \
  build-essential git curl wget ca-certificates \
  unzip xz-utils bzip2 zstd cpio file rsync \
  cmake ninja-build pkg-config bc bison flex \
  python3 python3-pip python3-venv python3-dev \
  libssl-dev libelf-dev libncurses-dev libxml2-dev libgnutls28-dev \
  device-tree-compiler gdisk dosfstools mtools \
  clang lld llvm \
  gcc-aarch64-linux-gnu binutils-aarch64-linux-gnu \
  acpica-tools nasm uuid-runtime jq \
  qemu-utils e2fsprogs

echo "== 4. 版本汇总 =="
{
  echo "os:      $(. /etc/os-release; echo "$PRETTY_NAME")"
  echo "kernel:  $(uname -r)"
  echo "cpu:     $(nproc) vCPU"
  echo "clang:   $(clang --version | head -1)"
  echo "ld.lld:  $(ld.lld --version | head -1)"
  echo "dtc:     $(dtc --version)"
  echo "python3: $(python3 --version)"
  echo "cmake:   $(cmake --version | head -1)"
  echo "aarch64: $(aarch64-linux-gnu-gcc --version | head -1)"
} | tee /root/toolchain-versions.txt

echo "== 5. pip 换清华源 =="
python3 -m pip config set global.index-url https://pypi.tuna.tsinghua.edu.cn/simple 2>/dev/null || true
python3 -m pip --version

echo "done"
