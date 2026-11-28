#!/usr/bin/env bash
# 在 WSL 里克隆 UniXNU 的三个仓库（只读网络操作，不修改任何系统配置）
# 目录布局按官方命令 ./unixnu fetch -D ../UniXNU-NX769J 的要求做成兄弟目录：
#   /root/unixnu/UniXNU
#   /root/unixnu/UniXNU-sm8550-common
#   /root/unixnu/UniXNU-NX769J
set -u
ROOT=/root/unixnu
mkdir -p "$ROOT"
cd "$ROOT" || exit 1

clone() {
  name="$1"; url="$2"
  if [ -d "$name/.git" ]; then
    echo "[skip] $name 已存在"
    return 0
  fi
  echo "[clone] $name <- $url"
  s=$(date +%s)
  if git clone --quiet "$url" "$name"; then
    e=$(date +%s)
    sz=$(du -sm "$name" | cut -f1)
    head=$(git -C "$name" rev-parse --short HEAD)
    echo "[ok]    $name  ${sz} MB  $((e-s))s  HEAD=$head"
  else
    echo "[fail]  $name"
    return 1
  fi
}

clone UniXNU                https://github.com/UniXNU/UniXNU.git
clone UniXNU-sm8550-common  https://github.com/UniXNU/UniXNU-sm8550-common.git
clone UniXNU-NX769J         https://github.com/xwsjjctz/UniXNU-NX769J.git

echo
echo "== 汇总 =="
for d in UniXNU UniXNU-sm8550-common UniXNU-NX769J; do
  if [ -d "$ROOT/$d/.git" ]; then
    printf '%-24s %5s MB  %s  %s\n' "$d" "$(du -sm "$ROOT/$d" | cut -f1)" \
      "$(git -C "$ROOT/$d" rev-parse --short HEAD)" \
      "$(git -C "$ROOT/$d" log -1 --format=%cd --date=short)"
  else
    printf '%-24s MISSING\n' "$d"
  fi
done
