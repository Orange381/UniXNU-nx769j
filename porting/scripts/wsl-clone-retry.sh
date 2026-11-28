#!/usr/bin/env bash
# 清掉卡住的半成品，改用 ghfast.top 镜像浅克隆（GitHub 直连大文件在 5MB 左右会断流）
set -u
ROOT=/root/unixnu
pkill -f "git clone" 2>/dev/null
sleep 1
rm -rf "$ROOT/UniXNU" "$ROOT/UniXNU-sm8550-common" "$ROOT/UniXNU-NX769J"
mkdir -p "$ROOT"
cd "$ROOT" || exit 1

clone() {
  local name="$1" url="$2"
  echo "[clone] $name"
  local s=$(date +%s)
  if timeout 600 git clone --depth 1 --quiet "$url" "$name"; then
    local e=$(date +%s)
    echo "[ok] $name  $(du -sm "$name"|cut -f1) MB  $((e-s))s  HEAD=$(git -C "$name" rev-parse --short HEAD)"
  else
    echo "[fail] $name"
    return 1
  fi
}

clone UniXNU               https://ghfast.top/https://github.com/UniXNU/UniXNU.git
clone UniXNU-sm8550-common https://ghfast.top/https://github.com/UniXNU/UniXNU-sm8550-common.git
clone UniXNU-NX769J        https://ghfast.top/https://github.com/xwsjjctz/UniXNU-NX769J.git

echo
echo "== 汇总 =="
for d in UniXNU UniXNU-sm8550-common UniXNU-NX769J; do
  if [ -d "$ROOT/$d/.git" ]; then
    printf '%-24s %5s MB  %s  %s\n' "$d" "$(du -sm "$ROOT/$d"|cut -f1)" \
      "$(git -C "$ROOT/$d" rev-parse --short HEAD)" \
      "$(git -C "$ROOT/$d" log -1 --format=%cd --date=short 2>/dev/null)"
  else
    printf '%-24s MISSING\n' "$d"
  fi
done