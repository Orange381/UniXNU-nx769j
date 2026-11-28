#!/usr/bin/env bash
set -u
cd /root/unixnu/UniXNU-NX769J || exit 1
git config user.name  >/dev/null 2>&1 || git config user.name  "nx769j porting"
git config user.email >/dev/null 2>&1 || git config user.email "porting@localhost"
if git rev-parse --verify port/ipados-17.7.11 >/dev/null 2>&1; then
  git checkout -q port/ipados-17.7.11
else
  git checkout -q -b port/ipados-17.7.11
fi
echo "branch: $(git rev-parse --abbrev-ref HEAD)  HEAD=$(git rev-parse --short HEAD)"
sed -i 's|^os_profile = "ios-16.5-20F66"|os_profile = "ipados-17.7.11-21H461"|' board.toml
sed -i 's|"os:configs/ios.config"|"os:configs/ipados.config"|' board.toml
echo
echo "== git diff =="
git --no-pager diff -- board.toml