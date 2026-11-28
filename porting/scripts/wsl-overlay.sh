#!/usr/bin/env bash
set -eu
D=/root/unixnu/UniXNU-NX769J
U=/root/unixnu/uefi-sheng
mkdir -p "$U/Platforms/ZTE" "$U/Resources/Configs"
cp -a "$D/firmware/Platforms/ZTE/nx769jPkg" "$U/Platforms/ZTE/"
cp -a "$D/firmware/Resources/Configs/nx769j.toml" "$U/Resources/Configs/"
ls -l "$U/Platforms/ZTE/nx769jPkg" | head
echo "--- config head ---"
head -20 "$U/Resources/Configs/nx769j.toml"