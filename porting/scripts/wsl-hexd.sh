#!/usr/bin/env bash
set -u
od -A d -t x1 -N 128 /mnt/d/9pios/porting/out/boot.img
echo "--- as ascii ---"
od -A d -c -N 64 /mnt/d/9pios/porting/out/boot.img