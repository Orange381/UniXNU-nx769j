#!/usr/bin/env bash
cd /root/unixnu/UniXNU || exit 1
echo "== docs/guide/requirements.md =="
sed -n '1,80p' docs/guide/requirements.md 2>/dev/null