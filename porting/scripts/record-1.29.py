#!/usr/bin/env python3
"""Append the iOS 16.5 polish session to the porting record.

The record is UTF-8; Windows `Add-Content -Encoding UTF8` mangles CJK on this
host, so every append goes through Python from WSL.
"""
from __future__ import annotations

import pathlib

RECORD = pathlib.Path('/mnt/d/9pios/porting/records/nx769j.md')

SECTION = '''
## 1.29 iOS 16.5 打磨：满屏画布、日志收敛与后续三项

### 1.29.1 满屏画布（nx769j_canvas=fill）
- 现象：默认 iPhone X 画布 1125x2436 居中贴到 1116x2480 面板，上下各 22 行黑边、左右各裁 4 列；改成 `nx769j_canvas=native`（画布取面板原生 1116x2480）后用户报 **顶部状态栏出现红条**，且 UIKit 拿到 372x826.67 点这种非 iPhone 尺寸。
- 新方案 `nx769j_canvas=fill`（`package/display/SweetFramebuffer.cpp`）：逻辑画布仍是 1125x2436，各 layer 先合成到自有 `fCompose` 缓冲，再用最近邻把整幅扩到面板：
  - 统一缩放 `2480/2436 = 1.01806`（横向同比，避免 1116/1117 的 1.9% 拉伸使圆变椭）；
  - 横向裁 `span = 1125*2480/2436 = 1096` 列，两侧各裁约 14 列（2.5%）；
  - `fColMap[fWidth]` / `fRowMap[fHeight]` 两张 uint16 表在 `start()` 里一次算好，present 时按行查表，单帧多一次 2.77M 像素的读。
  - 注意：表必须 `IOMalloc` 堆分配，内联数组会把 AppleCLCD 撑到 17,160 字节，触发 `KALLOC_SAFE_ALLOC_SIZE` 静态断言（`17160 <= 16384` 失败）——第一次编译就是这么挂的。
- 构建：`kernel.macho` sha256 `48302ba1d8d13f8ccbecfd1ba715a354542843ad318afa7de227c142e2bd1d77`（AMFI 补丁 `patched 0xfffffff004701750`），`boot.img` `205bc61670d8cdfc`（80,576,512 B），`vendor_boot.img` `a4d451be1b899406`（100,663,296 B）；22:36 三条 `{SUCCESS}` 刷 `boot_b`/`vendor_boot_b`/`vbmeta_b` 后 `--power=reset,1`，设备离开 9008 启动。

### 1.29.2 日志收敛（两全方案）
- 启动参数去掉 `-v debug=0x8`：内核不再打几十行 verbose，panic 屏照常显示。
- `package/display/SweetFramebuffer.cpp` 里 24 处 `IOLog(` 改成 `NX_ILOG(`：
```c
static bool nx769j_log_enabled = false;
#define NX_ILOG(...) do { if (nx769j_log_enabled) { IOLog(__VA_ARGS__); } } while (0)
```
  `start()` 里 `nx769j_log_enabled = PE_parse_boot_argn("nx769j_log", nxLogArg, sizeof(nxLogArg));`。
- 两全做法：平时静默；要排障时只改 payload 里的 `unixnu.toml`（`nx769j_log=1`，必要时加回 `-v`），重打 payload 约一分钟，不用重编内核。
- 脚本：`D:\\9pios\\porting\\scripts\\quiet-display-logging.py`、`D:\\9pios\\porting\\scripts\\fill-scale-canvas.py`。

### 1.29.3 vendor 固件不必读设备
- 用户建议 9008 直接 read vendor；实际上 `D:\\9pios\\stock\\super.img`（12,884,901,888 B）已经是原厂全量 124 个镜像中的完整 super，本地就能解包 `vendor`/`system` 取 GPU 固件，避免再动设备。
- 待办：解包 super（需 lpunpack 或自写 LP 元数据解析）→ 取 `gmu_gen70900.bin`、`gen70900_sqe.fw`、`gen70900_zap.mbn` → 接 Adreno 750。

### 1.29.4 电源/电池：现状是「完全没有」
- `dts/nx769j.dts` 里 grep `pmic|battery|charger|spmi` **零命中**；`package/` 只有 `KeyStoreBoard.cpp`、`cpu`、`display`、`gpu`、`hid`、`touch`，没有任何电池/充电代码。
- 官方 `docs/zh/porting/power.md` 要求：先确定传输方式（I2C 电量计 / DSP 电池管理器协议），再实现测量值解码与 power-source 服务。SM8650 走 PMIC（SPMI）+ BMS。
- 需要新增三块：① SPMI 控制器节点与驱动；② PM8550 充电器/电量计寄存器协议（节点从原厂 `dtbo.img` 取，非编造）；③ 暴露 AppleSmartBattery 一类的 power-source 服务。这是一整块新子系统，排在显示之后单独做。
'''

with RECORD.open('a', encoding='utf-8') as fh:
    fh.write(SECTION)

print(RECORD.stat().st_size)
