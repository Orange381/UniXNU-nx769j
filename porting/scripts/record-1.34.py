#!/usr/bin/env python3
"""Append section 1.34 to the port record (idempotent)."""
import pathlib

RECORD = pathlib.Path("/mnt/d/9pios/porting/records/nx769j.md")
MARK = "## §1.34"

BODY = """
## §1.34 关于本机修好；满屏黑边的两个成因与修复（2026-11-26）

### 关于本机确实好了，原因是 product-id
19:17 那版刷入后用户反馈「关于本机修复了」。该版包含的唯一身份新增是
`board.toml` 的 `[adt.product.bytes] product-id = "d3b5ffca33e4604460655adfd77fdfa4757e7e93"`
（真机 D73AP 的 EDT 记录 `0x35eac`，见 §1.32）。此前只覆盖 `[adt.root.string]` /
`[adt.product.string]` / `[adt.product.u32]` 时，`MGGetProductType()` 仍按 profile 的
iPhone X 值 `fd079b298144a7deb4d7c87fef3eb474d8f0e7eb` 查 libMobileGestalt 的产品表，
用户态按未知/iPhone X 处理，About 打不开。结论：**身份是否生效的判据是这 20 字节，
不是 model/compatible**。

本版另补 `[adt.root.string] serial-number = "FY233031006F"`（本机真实序列号，来自
Android 侧 ro.serialno；D73AP 的 EDT 里该键只是 syscfg 引用，本移植没有 syscfg，
只能给字面值）。

### 黑边成因一：图层被整体平移
`AppleCLCD::start()` 里
```c
fOffX = ((int32_t)nx769j_canvas_w - (int32_t)fWidth) / 2;   /* (1179-1116)/2 = 31 */
fOffY = ((int32_t)nx769j_canvas_h - (int32_t)fHeight) / 2;  /* (2556-2480)/2 = 38 */
```
而 `present()` 每帧执行 `dx -= fOffX; dy -= fOffY;`。该偏移本意是"画布比面板小、居中"；
现在画布 1179x2556 比面板大，且 IOMobileFramebuffer 已把逻辑画布缩到面板上（图层矩形
本来就是面板坐标），再减 31/38 等于把整幅画面往左上挪，右下各留一条未绘制的带。

### 黑边成因二：缩放采样越过已绘制区域
fill 模式旧映射表
```c
fColMap[x] = crop + x*span/fWidth;        /* 最大 1160，< 1179 */
fRowMap[y] = y*nx769j_canvas_h/fHeight;   /* 最大 2554，< 2556 */
```
右 18 列、下 76 行没有图层写过，`bzero` 之后为纯黑，被采样进来即黑边。

### 修复（两个幂等脚本，均打印 diff）
- `D:\\9pios\\porting\\scripts\\patch-fill-offset.py`：`fOffX = fFillMode ? 0 : …`、
  `fOffY = fFillMode ? 0 : …`。
- `D:\\9pios\\porting\\scripts\\patch-compose-identity.py`：fill 模式映射改 1:1
  （`fColMap[x] = x; fRowMap[y] = y;`），并删除不再使用的 `span`/`crop`。

### 构建与刷写
- 首次构建踩坑：只改 `package/display`、不删
  `tree/build/xnu/ios-obj/DEVELOPMENT_ARM64_BCM2837/mach.development.bcm2837.unstripped`
  时内核不会重链，`kernel.macho` sha256 原地不动（与 §1.31 同因）。
- 最终内核 `kernel.macho` sha256 `faa0e0a0435303f05a5a523222fdd82e56bb7460d06f5ce831d0b8fe89289937`。
- `boot.img` 80,576,512 B sha256 前 16 位 `daf835183f070185`；
  `vendor_boot.img` 100,663,296 B `78e02970ab7ef48d`；`vbmeta_disabled.img` 65,536 B。
- boot-args：`… sheng-no-lc=1 nx769j_canvas=fill`（画布仍 1179x2556，保持 14 Pro 排版）。
- 19:35:59 SAHARA 传输 1,530,436 B / 0.141 s；19:36:02–19:36:06 fh_loader 三条
  `{SUCCESS}`（boot_b 462810/19672、vendor_boot_b 632474/24576、vbmeta_b 487438/16，LUN4，
  4096 B/扇区，41.14 MBps）；19:36:12 `--power=reset,1` 复位。

### 待验证
黑边是否消失、是否铺满、顶部绿条是否仍无、灵动岛是否出现。
"""


def main() -> int:
    text = RECORD.read_text(encoding="utf-8")
    if MARK in text:
        print("section 1.34 already present")
        return 0
    RECORD.write_text(text.rstrip("\n") + "\n" + BODY, encoding="utf-8")
    print("appended, size=%d" % RECORD.stat().st_size)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
