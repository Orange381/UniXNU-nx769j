# UniXNU-NX769J

红魔 9 Pro（NX769J，SM8650，骁龙 8 Gen 3，Adreno 750）跑 UniXNU 的移植现场。

仓库里没什么包装，就是这台机器上真正跑过的东西：板级配置、内核补丁、驱动源码、CI 脚本，还有一路 panic 下来的记录。

## 现在什么进展

真机上验过的：

- 冷启动进 **iOS 16.5（20F66）桌面**，SpringBoard 能起，设置、照片、计算器点得开。
- **满屏**：面板 1116×2480，逻辑画布按 14 Pro 的 1179×2556 走，整体缩到面板上（约 2.4%，左右各裁 17 列），触控、返回手势、应用切换都正常。
- **骗系统说是 iPhone 14 Pro**：设置里显示 14 Pro，`MGGetProductType()` 拿到的是 D73AP 那个真实 product-id。顺手把"关于本机"打不开也一起治好了。
- **八核 + DVFS**：大小核分组、频率档位、TSENS 结温都有。
- **Adreno 750 的 GMU 起来了**：SMMU 上下文、GPU 时钟树、GMU 冷启动加 HFI 握手、GX 上电、CP_INIT、zap 加载，十级阶梯一级一级打过去，每级寄存器读数都留在笔记里。
- **GPU 用户态插件能编**：Turnip + metal2vulkan + AdrenoMetal，用 GitHub Actions 的 macOS runner 编出 `NativeAdrenoMetal.bundle`，塞进 payload，trust cache 也签好了。

没搞定的：

- **GPU 卡在最后一跳**。内核那边 `publish` 返回 0，accelerator 注册成功，`backboardd` 也确实来开设备了，但走到 `connection->mount()` 被拒，Metal 只好退回软渲染。读数在 [docs/GPU-STATUS.md](docs/GPU-STATUS.md)。
- **Data 卷不太稳**。macOS runner 生成的 100 GiB APFS 种子会卡开机 logo，没 panic，就一直重试；1 GiB HFS+ 能进桌面，但装不了东西。下一步打算照小米 14 那个仓库改成 32 GiB HFSX。
- **电源键、音量键、电池**都挂在 PMIC 上，现在只能插着线用。
- **Wi-Fi、蓝牙、音频**还没动。
- **开机刷屏**。CommCenter、gpsd、watchdog、mobileactivation 一直喊 `Too many corpses`。11-25 那版内核里有写 `disabled.plist` 的代码，后来补丁被冲掉了；2026-12-11 已经从归档内核里把那段恢复出来编进内核，还没上机验证。

## 直接下载

不想自己编的话，Release 里放了**最后一次上机确认能进桌面的那一对**（2026-12-09 刷入验证）：

- [ios16.5-gpu-bringup](https://github.com/Orange381/UniXNU-nx769j/releases/tag/ios16.5-gpu-bringup)
- `boot.img` sha256 `2ab2a4f9c623941df4da67eb13f0cb17373ce2fb2cfd478bb9fa3bb7a4e63b6a`
- `vendor_boot.img` sha256 `14ad4b07d9aa27aa0d7b06e5bc55babc484d05b4cfa4d1e37b384f31c584f9ea`
- 同一页有 `vbmeta_disabled.img`、`write_boot_b.xml`、这份说明和 GPU 进度

## 这机器有点特殊

fastboot 是阉过的：`getvar` 能读，`flash`、`boot`、`set-active` 一律回 `unknown command`。所以刷机只有 **9008 + fh_loader** 这一条路。

好消息是救得回来。我自己手滑过一次，动了 `boot_b`，最后用 firehose 把 PrimaryGPT 写回去才活过来，过程记在 [docs/porting-notes.md](docs/porting-notes.md) 末尾。这种事经历一次就够。

## 里面都有啥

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

`package/` 下的驱动是直接编进内核的，不是 kext，改完得重编内核。只跑 `--skip-kernel` 不会重新链接，我在这上面浪费过时间。

## 怎么编

环境是 WSL2 + Ubuntu 24.04，工具链装在 `/opt/unixnu-linux`，拿 UniXNU 的 `setup-toolchain.py` 装的，大概一小时。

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

有两个坑谁都会踩。

第一个，编译记录包装器得手动挂上。内核每个 `.o` 都要配一份 `.o.json`，不设 `CCACHE` 一个都不生成，然后 bootstrap 网关就以为早就编完了，直接失败：

```bash
export CCACHE="python3 /root/unixnu/UniXNU-NX769J/scripts/compile-records.py"
```

第二个，改完 `package/` 下的驱动，`ld` 不会重链，它只盯着 xnu 对象的时间戳。把链接产物删了再来：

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

`NX_GPU_ARTIFACT` 会把 CI 拿下来的插件解开、打 addon、签 trust cache，再塞进 payload；不传就跳过 GPU 那段。

## 怎么刷

只有 9008，三条命令：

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

写的都是 B 槽，A 槽留着原厂。userdata 不在上面这三条里；真想进桌面还得另外准备 iOS 的数据卷，那一步会把 userdata 盖掉，值不值得看你自己的机器。

进 9008 的姿势：长按电源 12 秒关机，拔线，两只手同时按住音量上+下再插线。设备管理器里冒出 `Qualcomm HS-USB QDLoader 9008 (COM7)` 就成了。

读分区要用 `<read>` 标签，别拿 `<program>` 加 `--convertprogram2read` 凑，会报 `XML not formed correctly`。还有 `--power=reset,1` 之后设备会退回 Sahara，下次刷之前得重新跑一遍 `QSaharaServer`。

## 调试开关

内核认这些 boot-arg，写在 `build-images.sh` 的 args 里：

| 参数 | 作用 |
| --- | --- |
| `-v debug=0x8` | 内核 verbose 日志，调试基本都要开 |
| `nx769j-console=1` | 打开 DVFS / 触摸心跳，默认关 |
| `nx769j-quiet=1` | GPU 阶梯只打一遍，不重复 |
| `nx769j-gpu=N` | GPU 阶梯，1–11 逐级上电，默认 0 关闭 |
| `sheng-gpu-addon=1` | 启用插件挂载（`/private/var/ngpu`） |
| `native-ownfs=hfs` | Data 卷按 HFS+ 挂载，而不是 APFS |
| `boot-ui-focus=launchd` | UI 栈采样，抓 SpringBoard 卡死用 |

## 文档

- **[docs/porting-notes.md](docs/porting-notes.md)** — 一路怎么走过来的。从 WSL 环境、UEFI 预检、payload 卷、prelink 空洞，到 16.5 打通、显示、身份伪装、GPU 十级阶梯。每段都写了什么症状、怎么定位、最后怎么解的。排 panic 先翻这篇。
- **[docs/troubleshooting.md](docs/troubleshooting.md)** — 按症状查：panic 原文 → 根因 → 怎么改。
- `porting/records/nx769j.md` — 最原始的记录，带时间戳和小节编号，塞了一堆没整理进上面两篇的东西（寄存器读数、日志片段、失败过的尝试）。

## 踩过的坑（速查）

- **prelink 段间空洞**：17.7.11（xnu-10063）在这套内核上必 panic `Unexpected fault in kernel static region`，`far` 落在 `__PLK_DATA_CONST` 和 `__PRELINK_DATA` 中间约 11 MB 的未映射区。17.7.11 这条路我放弃了，换的 16.5。
- **ABL 不看 `boot.img` 的 ramdisk**：它把 `vendor_boot` 的 vendor ramdisk 当 initrd 用，所以 payload 得用 `./unixnu vendor_boot --ramdisk` 重新打进 `vendor_boot_b`。
- **serial-number 乱给会黑屏**：12 字节 ASCII 塞进去，不 panic，直接黑。`createSystemSerialNumberString()` 是按 21 字节 Apple blob 解的，`memcpy(SerialNo, serialNumber + 13, 8)` 越界读，console 还没建立就挂了。
- **机型身份看的是 product-id**：光改 `model` / `compatible` 没用，`MGGetProductType()` 只认 `[adt.product.bytes] product-id` 那 20 字节。
- **AMFI 补丁脚本不幂等**：第二次跑会报 `Expected one lookup of the AMFI service name, found 0`，假警报，源内核早被改过了，镜像本身是好的。
- **编内核前别 `export UNIXNU_IOS_VERSION`**：会让 `check_object()` 用错部署目标，报 `ArmDTPlatform: deployment (2, 1114112), expected (2, 1049856)`。GPU 归档那步需要这两个变量，编内核之前 `unset` 掉。

## 谢谢这些人

站在一堆人肩膀上：

- [UniXNU](https://github.com/UniXNU) 的工具链和 `UniXNU-sm8550-common`，没有它就没有内核和 payload 的构建入口。
- [xwsjjctz/UniXNU-NX769J](https://github.com/xwsjjctz/UniXNU-NX769J)，本仓库的 fork 源，最早的 NX769J 板级文件来自这里。
- Asultop 的原版 NX769J 移植，很多设备树参数那会儿就定下来了。
- [Mu-Silicium](https://github.com/Project-Silicium/Mu-Silicium) 的 UEFI，前置依赖，绕不开。
- [lonzzi/UniXNU-houji](https://github.com/lonzzi/UniXNU-houji)，小米 14，同 SoC 同 GPU，我们的 GPU 阶梯和插件流水线大量抄了它。
- 还有 sheng、oneplus-ace5 这些同代移植项目，以及 Apple 开源的 xnu。

## 许可

BSD-2-Clause-Patent，见 `LICENSE`。

`third_party/` 和 `package/` 里有些文件自带许可证头（AdrenoMetal、metal2vulkan、Mesa 相关的部分是 LGPL/GPL 混合），保留原样，不做重新许可。
