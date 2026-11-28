#!/usr/bin/env bash
U=/root/unixnu/UniXNU
sed -n '1,40p' "$U/scripts/build-mockfs-fixture.py"
echo "=== 别的板子怎么引用它 ==="
grep -rn 'build-mockfs-fixture' "$U" --include=*.toml --include=*.config --include=*.md 2>/dev/null | grep -v '/\.git/' | head