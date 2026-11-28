# UniXNU on RedMagic 9 Pro (NX769J / SM8650)

Booting Apple's iOS/iPadOS kernels and userland on the RedMagic 9 Pro (NX769J,
Snapdragon 8 Gen 3 / SM8650), built on [UniXNU](https://unixnu.com/) with the
Mu-Silicium UEFI as the boot loader.

Two tracks live here:

| Branch | Target | State |
|---|---|---|
| `main` (this one) | iPadOS 27.0.1 / 24A446, arm64e | kernel + payload work in progress, **never booted on hardware yet** |
| `ios16.5` | iOS 16.5 / 20F66, arm64 | **boots to the SpringBoard desktop**; release with flashable images below |

## iOS 16.5 — what already works

Grab the images from
[`ios16.5-desktop-v1`](https://github.com/Orange381/UniXNU-nx769j/releases/tag/ios16.5-desktop-v1).

- Boots to SpringBoard, touch works, full-screen output with no bars or color stripes
- Identifies as an iPhone 14 Pro (`iPhone15,2` / `D73AP`); "About" opens
- Local activation stub, no Apple servers involved

Not working yet: **GPU acceleration** (software-rendered UI), Wi-Fi/Bluetooth,
battery (must stay plugged in), power/volume keys, camera, audio.

## GPU bring-up status

The kernel-side Adreno 750 ladder passes end to end: GCC/GPUCC windows, CX/GX power
domains, AHB and SMMU clocks, the GMU SMMU context with verified routes, PLL lock plus
200/260 MHz clocks, GMU cold start with an HFI handshake, CP_INIT and a verified CP
memory write, zap load/relocate/authenticate, and publishing the
`NativeAdrenoMetal` accelerator.

Remaining gap: `clients opened` stays at 0 — userland never loads the Metal plugin, so
compositing and drawing still run on the CPU. Plugin loading plus the client allowlist
is the next step; performance work comes after.

## Flashing (9008 only)

This device's fastboot rejects `flash` and `boot` (`unknown command`), so every write
goes through Qualcomm 9008:

1. Power off, hold both volume keys, plug in USB -> `Qualcomm HS-USB QDLoader 9008 (COMx)`
2. `QSaharaServer.exe -p \\.\COM7 -s 13:C:\flash\prog_ufs_firehose_sm8650_ddr.elf`
3. `fh_loader.exe --port=\\.\COM7 --memoryname=ufs --noprompt --sendxml=C:\flash\write_boot_b.xml --search_path=C:\flash`
4. `fh_loader.exe --port=\\.\COM7 --memoryname=ufs --noprompt --power=reset,1`

Only `boot_b` (462810/19672), `vendor_boot_b` (632474/24576) and `vbmeta_b`
(487438/16) are written, on LUN4 with 4096-byte sectors. **Userdata is never
touched**, so Android data survives and you can go back by flashing the stock
`boot`/`vendor_boot`/`vbmeta` images to the same partitions.

## Build

Linux handles most of it (IPSW fetching, UDIF parsing, prelink inputs, payload
assembly, boot/vendor_boot packing). macOS is still required for AEA decryption of
the OS members via `/usr/bin/aea`, APFS seed creation with `hdiutil`/`diskutil`,
and the Metal userland. See `.github/workflows/` for both pipelines.

## Layout

```
board.toml          device configuration (SoC, ADT identity, partitioning)
configs/            build config fragments
dts/                device tree source for this board
package/            board drivers (display, input, storage personality, GPU)
patches/            patch series for xnu and the drivers
scripts/            helpers used while bringing the port up
porting.toml        structured porting record (13 areas)
porting/records/    narrative log of the whole bring-up
docs/               extra notes (see docs/porting-notes.md, docs/troubleshooting.md)
```

## Credits

Upstream UniXNU and Mu-Silicium; the NX769J baseline came from
[xwsjjctz/UniXNU-NX769J](https://github.com/xwsjjctz/UniXNU-NX769J); the GPU
approach was informed by the houji ports. No Apple IPSW, firmware, SDK or vendor
images are redistributed here.

---

# 中文

把 Apple 的 iOS / iPadOS 内核与用户态跑到红魔9 Pro（NX769J，骁龙 8 Gen3 / SM8650）上，
底座是 [UniXNU](https://unixnu.com/) + Mu-Silicium UEFI。

仓库里两条线：

| 分支 | 目标 | 状态 |
|---|---|---|
| `main`（当前） | iPadOS 27.0.1 / 24A446，arm64e | 内核与 payload 在推进，**还没上过真机** |
| `ios16.5` | iOS 16.5 / 20F66，arm64 | **已能进 SpringBoard 桌面**，发布页有可刷镜像 |

## iOS 16.5 现在能用的

镜像在 [`ios16.5-desktop-v1`](https://github.com/Orange381/UniXNU-nx769j/releases/tag/ios16.5-desktop-v1)。

- 开机进 SpringBoard、触控、全屏无黑边无彩条
- 识别为 iPhone 14 Pro（`iPhone15,2` / `D73AP`），「关于本机」可打开
- 本地激活替身，不连 Apple 服务器

还不能用：**GPU 加速**（界面软渲染）、Wi-Fi / 蓝牙、电池（只能插线）、电源键 / 音量键、相机、音频。

## GPU 进度

内核侧 Adreno 750 阶梯已全部打通：GCC/GPUCC 窗口、CX/GX 电源域、AHB 与 SMMU 时钟、
GMU 的 SMMU 上下文（路由校验通过）、PLL 锁定与 200/260 MHz 时钟、GMU 冷启动 + HFI 握手、
CP_INIT 与 CP 写内存、zap 加载/重定位/认证、发布 `NativeAdrenoMetal` 加速器。

卡点：`clients opened` 恒为 0 —— Metal 插件没被用户态真正加载，合成与绘制仍走 CPU。
下一步是插件加载与 `.clients` 白名单，性能优化在之后。

## 刷机（只能走 9008）

这机器的 fastboot 把 `flash` / `boot` 阉了（`unknown command`），所有写入都走高通 9008：

1. 关机 → 按住两个音量键 → 插 USB，出现 `Qualcomm HS-USB QDLoader 9008 (COMx)`
2. `QSaharaServer.exe -p \\.\COM7 -s 13:C:\flash\prog_ufs_firehose_sm8650_ddr.elf`
3. `fh_loader.exe --port=\\.\COM7 --memoryname=ufs --noprompt --sendxml=C:\flash\write_boot_b.xml --search_path=C:\flash`
4. `fh_loader.exe --port=\\.\COM7 --memoryname=ufs --noprompt --power=reset,1`

只写 `boot_b`（462810/19672）、`vendor_boot_b`（632474/24576）、`vbmeta_b`（487438/16），
LUN4、4096 字节扇区。**不动 userdata**，安卓数据保留；回安卓把原厂
`boot` / `vendor_boot` / `vbmeta` 刷回同样分区即可。

## 构建

大部分在 Linux 上做（拉 IPSW、UDIF 解析、prelink 输入、payload、boot/vendor_boot 打包）。
macOS 只留三件：用 `/usr/bin/aea` 解 AEA、用 `hdiutil`/`diskutil` 造 APFS 种子、Metal 用户态。
两条流水线都在 `.github/workflows/` 里。

## 目录

```
board.toml          板级配置（SoC、ADT 身份、分区）
configs/            构建配置片段
dts/                本板设备树
package/            板级驱动（显示、输入、存储 personality、GPU）
patches/            xnu 与驱动的补丁系列
scripts/            移植期的辅助脚本
porting.toml        结构化的移植记录（13 个 area）
porting/records/    全过程的叙述式记录
docs/               额外笔记（docs/porting-notes.md、docs/troubleshooting.md）
```

## 致谢

UniXNU 与 Mu-Silicium 上游；NX769J 基线来自
[xwsjjctz/UniXNU-NX769J](https://github.com/xwsjjctz/UniXNU-NX769J)；GPU 思路参考 houji 系列移植仓库。
本仓库不分发任何 Apple IPSW、固件、SDK 或厂商镜像。
