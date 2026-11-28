#!/usr/bin/env python3
"""Append section 1.30 (boot panic root cause, relink trap, GPU status) to the porting record."""
import os
import pathlib

RECORD = pathlib.Path(os.environ.get('NX_RECORD') or r'D:\9pios\porting\records\nx769j.md')
if not RECORD.exists():
    RECORD = pathlib.Path('/mnt/d/9pios/porting/records/nx769j.md')

TEXT = """
## 1.30 开机 panic 的真因：fill 画布的 compose 缓冲越界（2026-11-26 13:20）

### 1.30.1 症状
用户上机（`nx769j_canvas=fill` + `bzero` 版内核 `bc120168…`）后立刻 panic，开不了机：

```
Kernel data abort
pc:  0xfffffff0079ec02c
esr: 0x96000007
far: 0xfffffff01e07fda34
```

- `llvm-nm --numeric-sort` 找最近符号：pc 落在 `__ZN9AppleCLCD7presentERK17HoujiDisplayFrame+0xe40`。
- `esr 0x96000007` = same-EL data abort、translation fault level 3、read；`far` 在镜像后约 8 GB，是野指针读。
- 故障指令 `b86a796a ldr w10, [x11, x10, lsl #2]` 是 fill 模式缩放拷贝的内层循环（`drow[x] = srow[fColMap[x]]`），`x11 = fCompose + fRowMap[y]*nx769j_canvas_w`。

### 1.30.2 真因
`IOMobileFramebuffer` 交给 `present()` 的图层矩形是**面板坐标系**（1116×2480），而 fill 模式的 `fCompose` 按**逻辑画布**（1125×2436）分配：

```c
memcpy((void *)(dstPixels+(uint64_t)(dy+y)*(dstRowBytes/4)+(uint64_t)dx), ...);
```

`dy+h` 最大 2480 ⇒ 每帧最多写出缓冲末尾 `44 行 × 4500 B ≈ 198 KB`，踩坏 `IOMalloc` 紧随其后的分配。11-25 那版没崩只是运气（堆布局不同），红条/绿条本来就是同一越界的可见症状；本轮加了 `bzero` 改变堆布局，溢出正好砸到 `fRowMap`，缩放循环便用垃圾行号算出 `fCompose + 垃圾×1125×4`，读出 8 GB 外地址 —— 与 pc/esr/far 完全吻合。

### 1.30.3 修复（`porting/scripts/patch-compose-height.py`，已运行，幂等）
```c
+	uint32_t      fComposeRows;       /* max(canvas rows, panel rows): layer rects are panel-space */
 		fComposeRowBytes = nx769j_canvas_w * 4;
-		fCompose = (uint32_t *)IOMalloc((vm_size_t)fComposeRowBytes * nx769j_canvas_h);
+		fComposeRows = nx769j_canvas_h > fHeight ? nx769j_canvas_h : fHeight;
+		fCompose = (uint32_t *)IOMalloc((vm_size_t)fComposeRowBytes * fComposeRows);
-			bzero(fCompose, (size_t)fComposeRowBytes * nx769j_canvas_h);
+			bzero(fCompose, (size_t)fComposeRowBytes * fComposeRows);
+		 	 if(fFillMode&&(uint32_t)(dy+y)>=fComposeRows)break;
```
缩放循环不变，只走画布行（0…2435），底部 44 行仍按最后一个画布行拉伸，观感不变。

### 1.30.4 构建陷阱：只改 archive 不会重链内核（重要）
- `./unixnu build kernel` 会重跑 `build-nx769j-*.py` 生成各 archive，但 **`ld` 生成的 `tree/build/xnu/ios-obj/DEVELOPMENT_ARM64_BCM2837/mach.development.bcm2837.unstripped` 只按 xnu 对象判定**，archive 变化不会触发重链。
- 症状：改了 `SweetFramebuffer.cpp`（含类布局）后 `build kernel` 仍输出**同一个 `kernel.macho` sha**。本次连续三次（含回退 GPU 那次）都是陈旧产物，一度误判"GPU 从未链进内核"。
- 正确做法：改任何 `CONFIG_XNU_EXTRA_LD_ARCHIVES` 里的 archive 源码后，先 `rm -f $O/tree/build/xnu/ios-obj/DEVELOPMENT_ARM64_BCM2837/mach.development.bcm2837.unstripped` 再 `build kernel`。
- 本次重链后 `kernel.macho` sha256 `c630daec7ec4d4f8f55d91eeea78433e8cd8f603076ba7d63dbfbb923a1f78dc`；再经 `build-images.sh` 的 AMFI 内容补丁后落进 payload 的是 `fce6d6e964ff434331b3d500aea41e8dd29c8f3c508c6dbdf599d366d79f6530`。

### 1.30.5 待刷写镜像（13:17 构建，未上机）
| 文件 | 大小 | md5(前16) |
| --- | --- | --- |
| `boot.img` | 80,576,512 | `173db52ed7205362` |
| `vendor_boot.img` | 100,663,296 | `4e0a29c04eedc002` |
| `vbmeta_disabled.img` | 65,536 | `5b921583df244eda` |

刷写仍是 `QSaharaServer` → `fh_loader --sendxml=write_boot_b.xml` → `--power=reset,1`，分区几何 `boot_b` 462810/19672、`vendor_boot_b` 632474/24576、`vbmeta_b` 487438/16（4096 B/扇区）。

### 1.30.6 GPU 进度（本轮）
- 输入已全：`super.img` → `vendor_a`（LP 10.2，extent 单位是 512 B 扇区，之前按 4096 解析才越界）→ `fsck.erofs --extract` → 4 个固件 sha256 与 `scripts/data/nx769j-adreno-inputs.json` 的 pin 逐字节吻合；11 个 Linux v6.16 参考文件也已 pin 校验。
- 归档编译通过：修了 4 处（`kernel_target` 的 `sys.path`、recipe 真实路径在 `tree/build/xnu/ios-obj/...`、`UNIXNU` 回退、CLT `clang++` 默认 `arm64e-apple-macos26.0` 与 `-Werror` 冲突 ⇒ 显式 `-target`），外加补 `PRIO_DARWIN_GPU_DENY`；产出 `build/nx769j-gpu/libNX769JGpu.a`（37 objects，2,811,742 B）。
- **尚未真正链进内核**：`configs/nx769j_defconfig` 里 `-Wl,-force_load,…libNX769JGpu.a` 已按 1.30.4 的陷阱回退（下次启用必须同时删 mach 强制重链）。`porting.toml:328-332` 记录的既有结论不变：Turnip 已能枚举/分配/跑 compute，**图形 draw 挂死在 CP CCU flush（`RBBM_STATUS 0x00800005`）**，指向 GMU/HFI 启动状态，这是接 GPU 的真正难点，不是缺固件。
"""

RECORD.write_text(RECORD.read_text(encoding='utf-8') + TEXT, encoding='utf-8')
print('record bytes:', RECORD.stat().st_size)
