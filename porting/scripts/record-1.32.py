#!/usr/bin/env python3
"""Append section 1.32 (iPhone 14 Pro D73AP identity forged from the real device tree)."""
import os
import pathlib

RECORD = pathlib.Path(os.environ.get('NX_RECORD') or r'D:\9pios\porting\records\nx769j.md')
if not RECORD.exists():
    RECORD = pathlib.Path('/mnt/d/9pios/porting/records/nx769j.md')

TEXT = """
## 1.32 机型伪装 iPhone 14 Pro（D73AP），真值取自真实设备树（2026-11-26 19:05）

### 取数
- iOS 16.5 的 `Firmware/all_flash/DeviceTree.d73ap.im4p` 不再是 FDT：IM4P 里是 DER 包装的 LZFSE(`bvx2`) 流，解压后是 Apple 私有的 EDT 属性表（`char name[32] + u32 size + value[align4]`，size 最高位 = syscfg 运行时引用）。
- 工具链（都在 `porting/scripts/`）：
  - `fetch-d73ap-dt.py`：HTTP Range 读 ZIP EOCD/Zip64 定位器 + 中央目录，只取 48,294 B 的那个条目（不下载 6.9 GB）；修了两个坑：Zip64 里该读定位器而不是记录自身的 size 字段（否则 416），中央目录记录格式串应为 `<4s6H3L5H2L`。
  - `extract-edt-keys.py`：按记录边界遍历，输出每个键的全部候选（含 syscfg 引用），拒绝越界候选。
- 产物：`/root/ipsw/DeviceTree.d73ap.im4p`（sha256 `080e49dfd4f9b83efe329cf359322e9d52098eb73753b757ef8036998c4db243`）、`DeviceTree.d73ap.raw`（240,312 B 解压后）、`d73ap-edt-keys.json`。
- 真值（iPhone15,2 / 16.5 20F66）：`model=iPhone15,2`、`target-type=D73`、`target-sub-type=D73AP`、根 `compatible` 前三项 `D73AP / iPhone15,2 / AppleARM`、`product-name=iPhone 14 Pro`、`product-description=iPhone 14 Pro`、`artwork-device-subtype=2556`、`artwork-scale-factor=3`、`artwork-device-idiom=phone`、`artwork-display-gamut=P3`、`wifi-chipset=4387`、`baseband-chipset=mav22`、`graphics-featureset-class=APPLE8`、`graphics-featureset-fallbacks=APPLE7:APPLE6:APPLE5:APPLE4:APPLE3:APPLE3v1:APPLE2:APPLE1:GLES2,0`；`unique-model` 在该设备树中不存在；`board-id`/`chip-id` 为空记录。

### 落地
- `porting/scripts/patch-identity-d73ap.py` 在 `board.toml` 的 `[payload.adt]` 之前插入顶层 `[adt.root.string]`、`[adt.product.string]`、`[adt.product.u32]`（`profiles.load()` 的 `merge()` 会把 board.toml 盖在 OS profile 之上，于是 iPhone X 的 D22AP 值被替换）。只改配置，未改内核。
- 验证：从新 `payload.img` 抽出 `kernel.macho.adt`（15,420 B），`strings` 命中 `D73AP`、`iPhone15,2`、`iPhone 14 Pro`、`APPLE8`、`4387`、`mav22`。
- 镜像（`build-images.sh --skip-kernel`，`NX_DATA=/mnt/d/9pios/seed/hfs1g.dbr`）：`boot.img` md5 `874ab26dc19773618736f83c7540aad3`、`vendor_boot.img` md5 `9950847c869e4eadb15e00f0d9eaa893`；19:04–19:05 三条 `{SUCCESS}` + `--power=reset,1`，设备离开 9008。
- 已知未做：画布仍是 iPhone X 的 1125×2436（14 Pro 逻辑尺寸 1179×2556 / 393×852 pt），状态栏与 System Aperture 的排版可能因此不匹配，下一步视上机表现决定是否把 iOS 的显示参数也提到 14 Pro。
"""

RECORD.write_text(RECORD.read_text(encoding='utf-8') + TEXT, encoding='utf-8')
print('record bytes:', RECORD.stat().st_size)
