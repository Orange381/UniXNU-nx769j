#!/usr/bin/env bash
U=/root/unixnu/UniXNU
echo "== 主仓里提到 CodeSignature 的地方 =="
grep -rn "CodeSignature" $U --include=*.py --include=*.sh --include=*.toml --include=*.patch -l 2>/dev/null | head
echo
grep -rn "CodeSignature" $U/scripts/*.sh $U/scripts/*.py 2>/dev/null | head -10
echo
echo "== installhdrs 段（build-xnu-4k-baseline.sh 140-160）=="
sed -n '140,160p' $U/scripts/build-xnu-4k-baseline.sh