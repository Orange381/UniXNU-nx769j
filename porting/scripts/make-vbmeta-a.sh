#!/bin/bash
set -eu
cd /root
python3 avbtool.py make_vbmeta_image \
  --flags 3 \
  --algorithm NONE \
  --padding_size 65536 \
  --output /root/vbmeta_a_disabled.img
ls -l /root/vbmeta_a_disabled.img
python3 avbtool.py info_image --image /root/vbmeta_a_disabled.img 2>&1 | head -20
cp /root/vbmeta_a_disabled.img /mnt/d/9pios/stock/vbmeta_a_disabled.img
ls -l /mnt/d/9pios/stock/vbmeta_a_disabled.img
