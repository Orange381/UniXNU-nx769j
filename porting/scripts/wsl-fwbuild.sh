#!/usr/bin/env bash
set -u
cd /root/unixnu/UniXNU || exit 1
./unixnu build firmware -D ../UniXNU-NX769J --uefi /root/unixnu/uefi-sheng -j 8 2>&1 | tee /root/unixnu/fwbuild.log | tail -40
echo "RC=${PIPESTATUS[0]}"