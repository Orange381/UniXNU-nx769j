#!/usr/bin/env python3
"""Append section 1.31 (fill canvas rolled back, boot-restore build flashed)."""
import os
import pathlib

RECORD = pathlib.Path(os.environ.get('NX_RECORD') or r'D:\9pios\porting\records\nx769j.md')
if not RECORD.exists():
    RECORD = pathlib.Path('/mnt/d/9pios/porting/records/nx769j.md')

TEXT = """
## 1.31 满屏画布回退，先恢复可开机（2026-11-26 18:54）

- 上机反馈：`c630daec…`（compose 尺寸已修）仍然 panic，用户要求"别研究了，先能开机"，并把机型伪装/灵动岛作为后续目标。
- 定位结论（保留待查）：新内核里旧 panic 地址 `0xfffffff0079ec02c` 已经是 `bl ___ubsan_handle_add_overflow_minimal`，不可能再触发同一条 data abort ⇒ 若屏幕上的 pc 与旧值逐字相同，则跑的不是新内核；用户未提供本轮 pc/esr/far，暂无法区分"旧内核"与"新 bug"。
- 回退做法：
  - `git -C /root/unixnu/UniXNU-NX769J checkout -- package/display/SweetFramebuffer.cpp`（回到 `4b0c8f2` 的桌面验证版），改动先存 `/root/display-fill-canvas.patch`（309 行，含 fill 模式 + `NX_ILOG` 静默 + `bzero` + `fComposeRows`）。
  - `porting/scripts/build-images.sh` 的 args 去掉 `nx769j_canvas=fill`（diff 一行），于是回到 iPhone X 画布居中显示（左右黑边）。
  - 强制重链（删 `mach.development.bcm2837.unstripped`）后 `kernel.macho` sha256 `1409f168ae4faa29461387a6cc1319d3861fa503018a0c049015ef9433bef5ae`。
- 镜像与刷写（18:53–18:54）：`boot.img` md5 `2cf051d93e0348af`（80,576,512 B）、`vendor_boot.img` md5 `e10dcd9c61e0a189`（100,663,296 B），`vbmeta_disabled.img` 仍为 65,536 B（未改，随 xml 一起写回 `vbmeta_b`）；三条 `{SUCCESS}` + `{All Finished Successfully}`，`--power=reset,1` 后 COM7 消失。
- 待用户确认：能否进桌面、顶部绿线是否消失。
- 机型伪装（iPhone 14 Pro / `D73AP`）受阻于网络：`updates.cdn-apple.com` 的 6.9 GB IPSW 下不动（WSL DNS 报 `Temporary failure in name resolution`）。已写 `porting/scripts/fetch-d73ap-dt.py`：用 HTTP Range 只读 ZIP 中央目录 + `Firmware/all_flash/DeviceTree.d73ap.im4p`（约 40 KB），再用本地 FDT 解析器打印 `target-type`/`compatible`/`unique-model`/`product-name`/`artwork-*` 等真值，网络恢复即可执行。
- 本地现有 IPSW 都不含 D73AP：`/root/ipsw/20F66.ipsw` 只有 `DeviceTree.d22ap/d221ap`，`21H461.ipsw` 只有 `j120ap/j121ap/j207ap/j208ap`。
"""

RECORD.write_text(RECORD.read_text(encoding='utf-8') + TEXT, encoding='utf-8')
print('record bytes:', RECORD.stat().st_size)
