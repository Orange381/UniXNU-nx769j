#!/usr/bin/env bash
set -u
cd /root/unixnu/UniXNU || exit 1
./unixnu build --help 2>&1 | head -40