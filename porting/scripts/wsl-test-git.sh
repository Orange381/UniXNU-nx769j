#!/usr/bin/env bash
# 测试从几个源克隆 GitHub 仓库的真实速度（只读测试，用完即删 /tmp 下的试探目录）
set -u
REPO="UniXNU/UniXNU-sm8550-common"
try() {
  name="$1"; url="$2"
  rm -rf /tmp/gittest
  s=$(date +%s.%N)
  out=$(timeout 90 git clone --depth 1 --quiet "$url" /tmp/gittest 2>&1)
  rc=$?
  e=$(date +%s.%N)
  dt=$(echo "$e - $s" | bc)
  if [ $rc -eq 0 ]; then
    sz=$(du -sm /tmp/gittest | cut -f1)
    printf '%-22s OK   %5ss  %4s MB\n' "$name" "$(printf '%.1f' "$dt")" "$sz"
  else
    printf '%-22s FAIL %5ss  %s\n' "$name" "$(printf '%.1f' "$dt")" "$(echo "$out" | tail -1 | cut -c1-90)"
  fi
  rm -rf /tmp/gittest
}

echo "== GitHub 克隆速度测试（浅克隆一个很小的仓库）=="
try "direct"        "https://github.com/${REPO}.git"
try "ghfast.top"    "https://ghfast.top/https://github.com/${REPO}.git"
try "gitclone.com"  "https://gitclone.com/github.com/${REPO}.git"
try "ghproxy.net"   "https://ghproxy.net/https://github.com/${REPO}.git"
echo "done"
