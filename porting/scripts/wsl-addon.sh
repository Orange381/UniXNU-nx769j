#!/usr/bin/env bash
ls /root/unixnu/UniXNU/patches/xnu/ | grep -i 'payload\|mfree\|addon' 
echo "---soc---"
ls /root/unixnu/UniXNU-sm8550-common/patches/xnu/
echo "---谁引用 payload-addon-release---"
grep -rn 'payload-addon-release' /root/unixnu/UniXNU /root/unixnu/UniXNU-NX769J --include=*.toml --include=series 2>/dev/null | grep -v '\.git' | head