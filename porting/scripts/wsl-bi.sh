#!/usr/bin/env bash
set -u
cd /root/unixnu/UniXNU || exit 1
grep -n "pack\|magic\|page\|header_version\|ANDROID" scripts/unixnu/bootimg.py | head -40