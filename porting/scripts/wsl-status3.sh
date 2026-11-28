#!/usr/bin/env bash
cd /root/unixnu/UniXNU
./unixnu status -D ../UniXNU-NX769J 2>&1 | grep -c '^patch'
./unixnu status -D ../UniXNU-NX769J 2>&1 | grep '^patch' | tail -35