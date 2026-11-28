<a id="top"></a>
**English** &nbsp;|&nbsp; [中文](#zh) &nbsp;|&nbsp; [GPU status](#gpu) &nbsp;|&nbsp; [Flash](#flash) &nbsp;|&nbsp; [27 track](#track27)

# UniXNU on RedMagic 9 Pro (NX769J / SM8650)

Apple's iOS / iPadOS kernels and userland on the RedMagic 9 Pro (NX769J, Snapdragon 8 Gen 3 /
SM8650), on top of [UniXNU](https://unixnu.com/) and the Mu-Silicium UEFI.

This README is the same on every branch. What differs is the branch content:

| Branch | Target | State |
|---|---|---|
| `ios16.5` | iOS 16.5 / 20F66, arm64 | **boots to the SpringBoard desktop**, flashable images released |
| `main` | iPadOS 27.0.1 / 24A446, arm64e | kernel and payload build in progress, **never booted on hardware yet** |
| `port/ipados-17.7.11` | iPadOS 17.7.11 / 21H461 | parked: prelink leaves an 11 MB unmapped hole in `__PRELINK_DATA` |

## Status

**iOS 16.5 (usable, experimental).** Boots to SpringBoard; touch works; full-screen output
with no bars or color stripes; the device identifies as an iPhone 14 Pro (`iPhone15,2` /
`D73AP`) and "About" opens; activation is a local stub, no Apple servers involved.

Not working yet: **GPU acceleration** (software-rendered UI), Wi-Fi/Bluetooth, battery (must
stay plugged in), power/volume keys, camera, audio.

Images: [`ios16.5-desktop-v1`](https://github.com/Orange381/UniXNU-nx769j/releases/tag/ios16.5-desktop-v1)
— `boot.img`, `vendor_boot.img`, `vbmeta_disabled.img`, `write_boot_b.xml`, `SHA256SUMS.txt`.

<a id="track27"></a>
**iPadOS 27 (in progress).** The arm64e kernel is assembled in CI and locally: IPSW fetch,
AEA decryption, per-volume VerifiedRoot policies and prelink inputs all work, but the kernel
link is blocked. Two concrete blockers:

1. **ld64 assertion** in our own archives — `OutputFile.cpp:3358: Assertion 'addressA != addressB' failed`,
   because clang-24 emits an `__DATA,__common` global and an `ltmpN` local at the same address.
2. **CI step 18** (`Pin the seed volume UUID`) still fails after the seed is produced, before the
   kernel step; the job log is flooded by the disk-reclaim step, which makes diagnosis slow.

Still missing for 27: an arm64e-sized display driver (the current one is the 16.5-era 1125x2436
canvas, an iPhone 18 Pro panel is 1206x2622), and a Data seed whose UUID matches
`CONFIG_XNU_OWNER_DATA_VOLUME_UUID`.

<a id="gpu"></a>
## GPU bring-up status

The kernel-side Adreno 750 ladder passes end to end:

| Stage | What | Result |
|---|---|---|
| 1 | GCC / GPUCC window mapping and register snapshot | OK |
| 2-3 | CX power domain, AHB and SMMU clocks | OK |
| 4 | GMU SMMU context (stream 5, routes verified) | OK |
| 6 | PLL0/PLL1 lock, hub 200 MHz, GMU 260 MHz | OK |
| 7 | GMU cold start + HFI handshake (`cm3 1`, `fw-error 0`) | OK |
| 8 | GX power-up, HFI perf/bandwidth votes | OK |
| 9 | CP_INIT and a verified CP memory write | OK |
| 10 | zap firmware load, relocate, authenticate | OK |
| 11 | Publishing the `NativeAdrenoMetal` accelerator (`submit -> 0`, stage `fc`) | registered, no client connects |

Remaining gap: `clients opened` stays at 0, so userland never loads the Metal plugin and
compositing stays on the CPU. Plugin loading plus the client allowlist is the next step;
performance work comes after that.

<a id="flash"></a>
## Flashing (9008 only)

This device's fastboot rejects `flash` and `boot` (`unknown command`), so every write goes
through Qualcomm 9008.

1. Power off, hold both volume keys, plug in USB -> `Qualcomm HS-USB QDLoader 9008 (COMx)`
2. `QSaharaServer.exe -p \\.\COM7 -s 13:C:\flash\prog_ufs_firehose_sm8650_ddr.elf`
3. `fh_loader.exe --port=\\.\COM7 --memoryname=ufs --noprompt --sendxml=C:\flash\write_boot_b.xml --search_path=C:\flash`
4. `fh_loader.exe --port=\\.\COM7 --memoryname=ufs --noprompt --power=reset,1`

| Partition | LUN | Start sector | Sectors |
|---|---|---|---|
| `boot_b` | 4 | 462810 | 19672 |
| `vendor_boot_b` | 4 | 632474 | 24576 |
| `vbmeta_b` | 4 | 487438 | 16 |

4096-byte sectors. **Userdata is never touched**, so Android data survives; go back by
flashing the stock `boot` / `vendor_boot` / `vbmeta` to the same partitions.

## Build

Linux does most of it: IPSW fetch, UDIF parsing, prelink inputs, payload assembly,
`boot`/`vendor_boot` packing. macOS is still needed for three things: AEA decryption through
`/usr/bin/aea`, APFS seed creation with `hdiutil`/`diskutil`, and the Metal userland. Both
pipelines live in `.github/workflows/`.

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
docs/               extra notes (docs/porting-notes.md, docs/troubleshooting.md)
```

## Credits

Upstream UniXNU and Mu-Silicium; the NX769J baseline came from
[xwsjjctz/UniXNU-NX769J](https://github.com/xwsjjctz/UniXNU-NX769J); the GPU approach was
informed by the houji ports. No Apple IPSW, firmware, SDK or vendor images are redistributed
here.

---

<a id="zh"></a>
[English](#top) &nbsp;|&nbsp; **中文** &nbsp;|&nbsp; [GPU 进度](#gpu-zh) &nbsp;|&nbsp; [刷机](#flash-zh) &nbsp;|&nbsp; [27 进度](#track27-zh)

# UniXNU 移植：红魔9 Pro（NX769J / SM8650）

把 Apple 的 iOS / iPadOS 内核与用户态跑到红魔9 Pro（NX769J，骁龙 8 Gen3 / SM8650）上，
底座是 [UniXNU](https://unixnu.com/) + Mu-Silicium UEFI。

这份 README 在每个分支都一样，不同的是分支内容：

| 分支 | 目标 | 状态 |
|---|---|---|
| `ios16.5` | iOS 16.5 / 20F66，arm64 | **已能进 SpringBoard 桌面**，发布页有可刷镜像 |
| `main` | iPadOS 27.0.1 / 24A446，arm64e | 内核与 payload 在编，**还没上过真机** |
| `port/ipados-17.7.11` | iPadOS 17.7.11 / 21H461 | 挂起：prelink 在 `__PRELINK_DATA` 里留了 11 MB 未映射空洞 |

## 状态

**iOS 16.5（可用，实验性）。** 开机进 SpringBoard、触控可用、全屏无黑边无彩条、识别为
iPhone 14 Pro（`iPhone15,2` / `D73AP`）且「关于本机」能打开、激活是本地替身不连 Apple 服务器。

还不能用：**GPU 加速**（界面软渲染）、Wi-Fi / 蓝牙、电池（只能插线）、电源键 / 音量键、相机、音频。

镜像：[`ios16.5-desktop-v1`](https://github.com/Orange381/UniXNU-nx769j/releases/tag/ios16.5-desktop-v1)
（`boot.img`、`vendor_boot.img`、`vbmeta_disabled.img`、`write_boot_b.xml`、`SHA256SUMS.txt`）。

<a id="track27-zh"></a>
**iPadOS 27（进行中）。** arm64e 内核在 CI 和本地同时在编：拉 IPSW、AEA 解密、逐卷
VerifiedRoot 策略、prelink 输入都通了，卡在内核链接。两个具体卡点：

1. **自家归档触发 ld64 断言**：`OutputFile.cpp:3358: Assertion 'addressA != addressB' failed` ——
   clang-24 给 `__DATA,__common` 全局变量和同址的 `ltmpN` 局部符号各生成一个 atom。
2. **CI 第 18 步**（`Pin the seed volume UUID`）在种子造出来之后、编内核之前仍失败；job 日志被
   「回收磁盘」那一步刷了几百 MB 噪声，定位很慢。

27 还缺：arm64e 尺寸的显示驱动（现在是 16.5 时代的 1125×2436 画布，18 Pro 面板是 1206×2622）、
以及和 `CONFIG_XNU_OWNER_DATA_VOLUME_UUID` 匹配的 Data 种子。

<a id="gpu-zh"></a>
## GPU 进度

内核侧 Adreno 750 的阶梯全部通过：GCC / GPUCC 窗口映射与寄存器快照、CX / GX 电源域、
AHB 与 SMMU 时钟、GMU 的 SMMU 上下文（stream 5，路由校验通过）、PLL0/PLL1 锁定与
hub 200 MHz / GMU 260 MHz、GMU 冷启动 + HFI 握手（`cm3 1`、`fw-error 0`）、GX 上电与
HFI 性能/带宽投票、CP_INIT 与 CP 写内存校验、zap 加载/重定位/认证、发布
`NativeAdrenoMetal` 加速器（`submit -> 0`、stage `fc`）。

卡点：`clients opened` 恒为 0 —— Metal 插件没被用户态真正加载，合成与绘制仍走 CPU。
下一步是插件加载与 `.clients` 白名单，性能在之后。

<a id="flash-zh"></a>
## 刷机（只能走 9008）

这机器的 fastboot 把 `flash` / `boot` 阉了（`unknown command`），所有写入都走高通 9008。

1. 关机 → 按住两个音量键 → 插 USB，出现 `Qualcomm HS-USB QDLoader 9008 (COMx)`
2. `QSaharaServer.exe -p \\.\COM7 -s 13:C:\flash\prog_ufs_firehose_sm8650_ddr.elf`
3. `fh_loader.exe --port=\\.\COM7 --memoryname=ufs --noprompt --sendxml=C:\flash\write_boot_b.xml --search_path=C:\flash`
4. `fh_loader.exe --port=\\.\COM7 --memoryname=ufs --noprompt --power=reset,1`

| 分区 | LUN | 起始扇区 | 扇区数 |
|---|---|---|---|
| `boot_b` | 4 | 462810 | 19672 |
| `vendor_boot_b` | 4 | 632474 | 24576 |
| `vbmeta_b` | 4 | 487438 | 16 |

扇区 4096 字节。**不动 userdata**，安卓数据保留；回安卓把原厂
`boot` / `vendor_boot` / `vbmeta` 刷回同样分区即可。

## 构建

大部分在 Linux 上做：拉 IPSW、UDIF 解析、prelink 输入、payload 组装、`boot` / `vendor_boot` 打包。
macOS 只留三件：用 `/usr/bin/aea` 解 AEA、用 `hdiutil` / `diskutil` 造 APFS 种子、Metal 用户态。
两条流水线都在 `.github/workflows/`。

## 目录

```
board.toml          板级配置（SoC、ADT 身份、分区）
configs/            构建配置片段
dts/                本板设备树
package/            板级驱动（显示、输入、存储 personality、GPU）
patches/            xnu 与驱动的补丁系列
scripts/            移植期的辅助脚本
porting.toml        结构化移植记录（13 个 area）
porting/records/    全过程叙述式记录
docs/               额外笔记（docs/porting-notes.md、docs/troubleshooting.md）
```

## 致谢

UniXNU 与 Mu-Silicium 上游；NX769J 基线来自
[xwsjjctz/UniXNU-NX769J](https://github.com/xwsjjctz/UniXNU-NX769J)；GPU 思路参考 houji 系列移植仓库。
本仓库不分发任何 Apple IPSW、固件、SDK 或厂商镜像。
