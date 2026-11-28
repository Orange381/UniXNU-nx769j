#!/usr/bin/env python3
"""Append section 1.35 to porting/records/nx769j.md (UTF-8, idempotent)."""

from pathlib import Path

RECORD = Path("/mnt/d/9pios/porting/records/nx769j.md")
MARK = "## 1.35 "

BODY = """## 1.35 显示裁剪修复、稳定基线与 GPU 归档首次真正链入

日期：2026-11-26 晚

### 1.35.1 显示：右/下"被裁掉"的真因
`package/display/SweetFramebuffer.cpp` 的 `AppleCLCD::present(const HoujiDisplayFrame &frame)`
在 fill 模式下把图层合成进 `fCompose`（1179×2556 逻辑画布），但拷贝前的裁剪仍按面板尺寸：

```c
if (w > (int32_t)fWidth - dx)  { w = (int32_t)fWidth - dx; }   /* fWidth  = 1116 */
if (h > (int32_t)fHeight - dy) { h = (int32_t)fHeight - dy; }  /* fHeight = 2480 */
```

于是画布右侧 63 列、底部 76 行永远没被写过：
1:1 映射表现为"被裁掉一截"，缩放映射表现为"把黑边拉进画面"。
`porting/scripts/patch-display-clip.py` 把裁剪改成按目标空间
（`fFillMode ? nx769j_canvas_w/fComposeRows : fWidth/fHeight`），构建后
`kernel.macho` sha256 `7fc33f0214dec40c6b415965b1aa718d2be7d36d4904a3069a316a057b049d09`，
`boot.img` `065083460fd9c095`、`vendor_boot.img` `07e785d4678432ed`。用户确认黑边消失、稳定，
定为后续 GPU 工作的基线（m10505）。

### 1.35.2 备份
`D:\\9pios\\archive\\ios16.5-fill-2026-11-26\\`：
`boot-identity-19h46.img`（`d5701ab5a2092f2d`）、`vendor_boot-identity-19h46.img`
（`d987b1b015b7b0d1`）、`boot-fallback-iphonex-canvas.img`（`eeb9c2189a49f89a`）、
`vendor_boot-fallback-iphonex-canvas.img`（`97b65319afc51a52`）、
`SweetFramebuffer.fill-identity.cpp`。

### 1.35.3 GPU 归档为什么"链不进去"（两个独立原因）
`libNX769JGpu.a` 放在 `CONFIG_XNU_EXTRA_LD_ARCHIVES` 里、路径也确实传给了 ld，
但内核里从来没有 GPU 代码。原因有两个：

1. **归档格式**：GPU 归档由 `xcrun ar rcs` 生成，在本机工具链上落到 **GNU ar 格式**
   （`!<arch>` 后的 `//` 长名表）。Apple ld64 直接拒绝：

   ```
   ld: warning: ignoring file .../libNX769JGpu.a, building for iOS-arm64 but attempting
   to link with file built for unknown-unsupported file format
   ( 0x21 0x3C 0x61 0x72 0x63 0x68 0x3E 0x0A 0x2F 0x2F  ... )
   ```

   同板的 display / probes 归档都是 BSD 格式（`#1/20` 扩展名），所以它们能链。
   修法：`porting/scripts/patch-gpu-ar-format.py` 把归档命令改成
   `llvm-ar --format=darwin rcs <archive> <objects>`。

2. **缺实现 + 缺宿主钩子**：`NativeAdrenoPool.cpp` 不在
   `scripts/data/nx769j-adreno-inputs.json` 的 `adreno740_sources` 里，于是
   `NativeAdrenoMemory.o` / `NativeAdrenoPublish.o` 引用的一批 `NativeAdrenoPool*()`
   没有定义；发布层还弱引用 `iokit_physical_descriptor_close_notify`
   （需要上游 `gpupool-device-pager-close` 这个 XNU 补丁，本仓库没有）。静态内核链接
   不能留未定义符号。
   修法：`porting/scripts/patch-gpu-sources.py` 加 `NativeAdrenoPool.cpp`、把发布层
   （`NativeAdrenoPublish.cpp`/`NativeAdrenoUserClient.cpp`/`NativeAdrenoSubmit.cpp`、
   `package/gpu/GpuPublish.cpp`）排除；`porting/scripts/patch-gpu-publish-stub.py` 在
   `package/gpu/GpuKernelStubs.cpp` 里补弱定义
   `nx769j_gpu::publish()` / `nx769j_gpu::publishReport()`。

### 1.35.4 结果
修完后 34 个对象、`kernel.macho` sha256 `eba876bcc5da1f9f92401af4bc...`，内核里出现
43 个 `nx769j_gpu` 符号、41 个 `ArmSmmu4K` 符号，以及
`_native_adreno_firmware_image` / `_native_adreno_sqe_firmware_image`
（GMU 与 SQE 固件本体已在镜像里）。
运行时仍由 boot-arg `nx769j-gpu=<mode>` 门控，默认 0 = 完全不启动。
镜像：`boot.img` `cb8253dfc759451d`、`vendor_boot.img` `a033e1cb1e7a0618`。

### 1.35.5 待办
- 先刷这版（GPU 关）做回归，确认与原基线行为一致；
- 再按 `nx769j-gpu=1`（时钟/上电）→ 3（GMU）→ 5（ring）→ 9（CP）逐级上机；
- 已知难点仍是 `porting.toml:328-332` 记录的 Turnip draw 挂 CP CCU flush
  （`RBBM_STATUS 0x00800005`），指向 GMU/HFI 启动状态（ACD、startup votes）。
"""


def main() -> None:
    text = RECORD.read_text(encoding="utf-8")
    if MARK in text:
        print("section 1.35 already present")
        return
    RECORD.write_text(text.rstrip("\n") + "\n\n" + BODY, encoding="utf-8")
    print(f"appended 1.35, file is now {RECORD.stat().st_size} bytes")


if __name__ == "__main__":
    main()
