#!/usr/bin/env bash
D=/root/unixnu/UniXNU-NX769J/scripts
grep -ln "deprecated-enum-enum-conversion" $D/*.py
echo "---"
grep -rn "Werror" $D/build-nx769j-*.py | head