#!/usr/bin/env bash
cd /root/unixnu/UniXNU-NX769J || exit 1
echo "== 文件 =="
ls -1
echo
echo "== board.toml 结构 =="
grep -n -E '^\[|^[a-z_]+ *=' board.toml | head -60
echo
echo "== os_profile / patch_series / config_fragments =="
grep -n -E 'os_profile|patch_series|config_fragments|soc_source|kit *=' board.toml
echo
echo "== feeds.toml =="
cat feeds.toml
echo
echo "== UniXNU 侧有哪些 os profile =="
ls /root/unixnu/UniXNU/profiles/os/