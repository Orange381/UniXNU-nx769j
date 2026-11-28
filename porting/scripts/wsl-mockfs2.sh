#!/usr/bin/env bash
U=/root/unixnu/UniXNU
echo "=== kernel.py 里 XNU_SOURCE_MOCKFS ==="
grep -rn 'XNU_SOURCE_MOCKFS\|mockfs' "$U/scripts/unixnu/"*.py | head -20
echo
echo "=== 谁生成 mockfs-fixture ==="
grep -rln 'mockfs-fixture\|mockfs_fixture' "$U" "$U/../UniXNU-NX769J" --include=*.py --include=*.sh --include=*.toml 2>/dev/null | grep -v '/\.git/' | head