#!/usr/bin/env bash
set -u
cd /root/unixnu/UniXNU || exit 1
echo "== defconfig =="
./unixnu defconfig nx769j_defconfig -D ../UniXNU-NX769J 2>&1 | tail -25
echo "exit=$?"
echo
echo "== status =="
./unixnu status 2>&1 | tail -45