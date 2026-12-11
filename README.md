# UniXNU-NX769J

红魔 9 Pro（NX769J，SM8650，骁龙 8 Gen 3，Adreno 750）的 UniXNU 移植。

这不是刷机包，也不是能日常用的系统。这是一份"我在这台机器上到底改了什么、为什么这么改"的现场记录：板级配置、内核补丁、驱动源码、CI 脚本，还有一份把每次 panic 都写下来的笔记。

如果你也在拿骁龙 8 Gen 3 的手机折腾 iOS，希望这里的东西能让你少走几天弯路。

## 现在跑到哪一步

真机验证过的：

- 冷启动进 **iOS 16.5（20F66）桌面**。SpringBoard 能起来，设置、照片、计算器这些系统应用能点开。
- **原生分辨率铺满**：1116×2480，1:1 像素，不缩放不留黑边。触控、返回手势、应用切换正常。
- **机型伪装成 iPhone 14 Pro**：设置里显示 iPhone 14 Pro，`MGGetProductType()` 返回 D73AP 的真实 product-id。这一步顺手修好了"关于本机"打不开。
- **八核 CPU + DVFS**：大小核分组、频率档位、TSENS 结温都有。
- **Adreno 750 的 GMU 起来了**：SMMU 上下文、GPU 时钟树、GMU 冷启动 + HFI 握手、GX 上电、CP_INIT、zap 加载，十级阶梯一级一级打通过，寄存器读数都在笔记里。
- **GPU 用户态插件能编出来**：Turnip + metal2vulkan + AdrenoMetal 用 GitHub Actions 的 macOS runner 编出 `NativeAdrenoMetal.bundle`，打进 payload，trust cache 也签好了。

还没解决的：

- **GPU 画不出来**。内核侧 `publish` 返回 0、accelerator 注册成功，但没有任何进程连上来（`clients opened` 恒为 0）。插件在 payload 里，挂载路径还在查。
- **Data 卷不稳**。macOS runner 生成的 100 GiB APFS 种子会卡开机 logo（没有 panic，一直在重试）；1 GiB HFS+ 能进桌面但装不了东西。下一步照小米 14 那个仓库改 32 GiB HFSX。
- **电源键、音量键、电池**。都挂在 PMIC 上，目前只能插着线用。
- **Wi-Fi、蓝牙、音频**。没开始。

要提醒的是：这台机器上没有"刷坏了再刷回去"这种轻松选项（原因见下一节），所以下面的每一步都是真机反复刷出来的。

## 这台机器的前提

- **Bootloader 必须真解锁**。红魔的 `ro.boot.flash.locked` 是给银行 App 看的假状态，真正的解锁位在 `devinfo` 分区（`/dev/block/sde62`）前 16 字节里，形如 `ANDROID-BOOT!` 开头的一段。
- **fastboot 是阉割的**：`getvar` 能读，`flash` / `boot` / `set-active` 一律返回 `unknown command`。刷机只有一条路，**9008 + fh_loader**。
- **会变砖，但能救**。我刷错过一次（动了 `boot_b`），最后靠 firehose 把 PrimaryGPT 写回去救活。救砖步骤在 [docs/porting-notes.md](docs/porting-notes.md) 末尾。
- **别碰 userdata**。这台机器的数据还在用，所有操作只动 `boot_b` / `vendor_boot_b` / `vbmeta_b`。

## 仓库结构

```
board.toml            板级描述：OS profile、内存、分区、ADT、payload 参数
porting.toml          机器可读的移植记录，每一步的结论和证据
feeds.toml            上游组件版本 pin
unixnu.lock           依赖锁
configs/              nx769j_defconfig（内核配置）
dts/nx769j.dts        设备树，从真机 dump 出来的，不是编的
os-profiles/          iOS 16.5 20F66 的 profile 覆盖
package/              板级驱动源码（gpu、display、cpu、touch、hid、KeyStoreBoard）
patches/              XNU 补丁 series + 驱动补丁
scripts/              构建脚本
porting/records/      开发记录（nx769j.md，按小节编号）
porting/scripts/      过程中写的一次性工具，都留着
porting/ci/           GitHub Actions workflow 源码
.github/workflows/    同上，GitHub 从这里跑
docs/                 给外人看的文档
```

`package/` 下的驱动是**编进内核**的，不是 kext。改完必须重编内核，`--skip-kernel` 会骗你。

## 构建

环境：WSL2 + Ubuntu 24.04，工具链装在 `/opt/unixnu-linux`（用 UniXNU 的 `setup-toolchain.py` 装，约一小时）。

```bash
cd ~/unixnu
git clone https://github.com/UniXNU/UniXNU.git
git clone https://github.com/UniXNU/UniXNU-sm8550-common.git
git clone https://github.com/<you>/UniXNU-nx769j.git UniXNU-NX769J
git clone --depth 1 https://github.com/Project-Silicium/Mu-Silicium.git uefi-sheng
```

```bash
cd UniXNU
./unixnu defconfig nx769j_defconfig -D ../UniXNU-NX769J
./unixnu build firmware -D ../UniXNU-NX769J --uefi ../uefi-sheng -j8
./unixnu build kernel  -D ../UniXNU-NX769J --ipsw /path/to/20F66.ipsw -j8
```

两个必踩的坑：

1. **编译记录包装器要手动注入**。内核每个 `.o` 都要一份 `.o.json`，不设 `CCACHE` 一个都不会生成，然后 bootstrap 网关会误判"已经 bootstrap 过"并失败：

   ```bash
   export CCACHE="python3 /root/unixnu/UniXNU-NX769J/scripts/compile-records.py"
   ```

2. **改 `package/` 下的驱动后 `ld` 不会重链**，它只看 xnu 对象的时间戳。必须删链接产物：

   ```bash
   rm -f out/nx769j/ios-16.5-20F66/nx769j/tree/build/xnu/ios-obj/DEVELOPMENT_ARM64_BCM2837/mach.development.bcm2837.unstripped
   ```

出镜像走 `scripts/build-images.sh`：

```bash
NX_DATA=/path/to/data-seed.dbr \
NX_GPU_ARTIFACT=/path/to/nx769j-gpu-user.zip \
NX_EXTRA_ARGS='nx769j-gpu=11 sheng-gpu-addon=1 -v debug=0x8 nx769j-console=1' \
bash scripts/build-images.sh --skip-kernel
```

`NX_GPU_ARTIFACT` 会把 CI 下来的插件解包、打 addon、签 trust cache 再塞进 payload；不传就跳过 GPU 那一段。

## 刷机

只能用 9008。三条命令：

```powershell
QSaharaServer.exe -p \\.\COM7 -s 13:prog_ufs_firehose_sm8650_ddr.elf
fh_loader.exe --port=\\.\COM7 --memoryname=ufs --noprompt `
  --sendxml=write_boot_b.xml --search_path=.
fh_loader.exe --port=\\.\COM7 --memoryname=ufs --noprompt --power=reset,1
```

`write_boot_b.xml` 就三条，扇区 4096 字节：

| 分区 | 起始扇区 | 扇区数 |
| --- | --- | --- |
| `boot_b` | 462810 | 19672 |
| `vendor_boot_b` | 632474 | 24576 |
| `vbmeta_b` | 487438 | 16 |

**不要往 A 槽（`boot_a`）写**，那是原厂留着救命的。也不要碰 `userdata`。

进 9008：长按电源 12 秒关机 → 拔线 → 两只手同时按住音量上+下再插线。设备管理器出现 `Qualcomm HS-USB QDLoader 9008 (COM7)` 就是进去了。

读分区要用 `<read>` 标签，不是 `<program>` 加 `--convertprogram2read`（后者会报 `XML not formed correctly`）。另外 `--power=reset,1` 之后设备回到 Sahara，下一次刷之前必须重跑 `QSaharaServer`。

## 调试开关

内核认这些 boot-arg，加在 `build-images.sh` 的 args 里：

| 参数 | 作用 |
| --- | --- |
| `-v debug=0x8` | 内核 verbose 日志，调试必开 |
| `nx769j-console=1` | 打开 DVFS / 触摸心跳，默认关 |
| `nx769j-quiet=1` | GPU 阶梯只打一遍，不重复 |
| `nx769j-gpu=N` | GPU 阶梯，1–11 逐级上电，默认 0 关闭 |
| `sheng-gpu-addon=1` | 启用插件挂载（`/private/var/ngpu`） |
| `native-ownfs=hfs` | Data 卷按 HFS+ 挂载，而不是 APFS |
| `boot-ui-focus=launchd` | UI 栈采样，抓 SpringBoard 卡死用 |

## 文档

- **[docs/porting-notes.md](docs/porting-notes.md)** — 完整开发过程。从 WSL 环境、UEFI 预检、payload 卷、prelink 空洞，到 16.5 打通、显示、身份伪装、GPU 十级阶梯。每一段都写了症状、怎么定位、最后怎么解决。**排 panic 先看这篇。**
- **[docs/troubleshooting.md](docs/troubleshooting.md)** — 按症状索引：panic 原文 → 根因 → 改法。
- `porting/records/nx769j.md` — 原始记录，带时间戳和小节编号，含大量没整理进上面两篇的细节（寄存器读数、日志片段、失败的尝试）。

## 已知的坑（速查）

- **prelink 段间空洞**：17.7.11（xnu-10063）在这套内核上必 panic `Unexpected fault in kernel static region`，`far` 落在 `__PLK_DATA_CONST` 与 `__PRELINK_DATA` 之间约 11 MB 的未映射区。17.7.11 这条路我放弃了，换的 16.5。
- **ABL 忽略 `boot.img` 的 ramdisk**：它把 `vendor_boot` 的 vendor ramdisk 当 initrd，所以 payload 要用 `./unixnu vendor_boot --ramdisk` 重新打进 `vendor_boot_b`。
- **serial-number 不能乱给**：12 字节 ASCII 会黑屏且不 panic，因为 `createSystemSerialNumberString()` 按 21 字节 Apple blob 解析，`memcpy(SerialNo, serialNumber + 13, 8)` 直接越界读，在 console 建立前就死了。
- **机型身份的关键是 product-id**：只改 `model` / `compatible` 没用，`MGGetProductType()` 只认 `[adt.product.bytes] product-id` 这 20 字节。
- **AMFI 补丁脚本不幂等**：第二次跑会报 `Expected one lookup of the AMFI service name, found 0`，是假警报（源内核已被改过），镜像本身是好的。
- **内核构建前不要 `export UNIXNU_IOS_VERSION`**：它会让 `check_object()` 用错部署目标，报 `ArmDTPlatform: deployment (2, 1114112), expected (2, 1049856)`。GPU 归档构建需要那两个变量，但内核构建前要 `unset`。

## 致谢

站在一堆人的肩膀上：

- [UniXNU](https://github.com/UniXNU) 的工具链和 `UniXNU-sm8550-common`，没有它就没有内核和 payload 的构建入口。
- [xwsjjctz/UniXNU-NX769J](https://github.com/xwsjjctz/UniXNU-NX769J)，本仓库的 fork 源，最早的 NX769J 板级文件来自这里。
- Asultop 的原版 NX769J 移植，很多设备树参数是那时候定下来的。
- [Mu-Silicium](https://github.com/Project-Silicium/Mu-Silicium) 的 UEFI，前置依赖。
- [lonzzi/UniXNU-houji](https://github.com/lonzzi/UniXNU-houji)，小米 14，同一颗 SoC、同一块 GPU。我们的 GPU 阶梯和插件流水线大量参考了它。
- 还有 sheng、oneplus-ace5 这些同代移植项目，以及 Apple 开源的 xnu。

## 许可

BSD-2-Clause-Patent，见 `LICENSE`。

`third_party/` 和 `package/` 里有些文件带自己的许可证头（AdrenoMetal、metal2vulkan、Mesa 相关的部分是 LGPL/GPL 混合），保留原样，不做重新许可。
