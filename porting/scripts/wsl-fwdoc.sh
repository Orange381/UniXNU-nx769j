#!/usr/bin/env bash
set -u
D=/root/unixnu/UniXNU-NX769J/docs/UEFI-FIRMWARE.md
grep -n "cp -\|rsync\|firmware/Resources\|firmware/Platforms\|--uefi\|Binaries" "$D" | head -30