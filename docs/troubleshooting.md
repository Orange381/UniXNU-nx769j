# 排障手册

按症状查。每条都是真机上撞过的，格式统一：**看到什么 → 为什么 → 怎么改**。

更长的定位过程在 [porting-notes.md](porting-notes.md)。

---

## 一、UEFI 与 payload

**`no boot entry found`（UEFI 菜单里）**
不是启动项的问题，是 payload 卷一个字节都没读到（提示出自 `UniXNUPkg/Library/UniXNULib/Config.c:1590`，只在所有卷都读失败时出现）。
先确认 payload 是不是打进了 `vendor_boot`：ABL 会忽略 `boot.img` 的 ramdisk 段，把 vendor ramdisk 当 initrd。用 `./unixnu vendor_boot --stock … --ramdisk payload.img` 重打。其次确认 `UniXNURamDiskDxe` 有没有自己拷一份内存（ABL 那块内存会被 UEFI 覆盖）。
另外，"能进菜单"不代表卷能读——`UniXNU.efi` 是从固件卷加载的。

**UEFI 黑屏 / 直接重启，串口什么都没有**
`nx769j.fdf` 的模块顺序错了。ramdisk 栈必须在 Bds 之前：`APRIORI.inc → DXE.inc → RAM.inc`。另外 `board.toml` 的 `[firmware.defines]` 里必须有 `WITH_PAYLOAD=1`，否则 `RAM.inc` 里的 `UniXNURamDiskDxe` / `DiskIoDxe` / `EnglishDxe` / `Fat` 会被 GenFds 整体丢掉，一个都不编。

**`CLANGPDB tool missing`**
不要 `export CLANG_BIN`。unixnu 自己会映射工具链，手动指过去它会拼出错路径（`…/clang-24/clang`）。

---

## 二、内核 panic

**`Unexpected fault in kernel static region`**
`far` 落在内核静态区但没映射。先算段边界：如果 `far` 在 `__PLK_DATA_CONST` 结尾和 `__PRELINK_DATA` 开头之间，就是 prelink 段间空洞（我们这里 11.4 MB）。根因是内核比真机 kernelcache 胖、`slide` 把 kext 段整体下移。`prelink.log` 里的 `runtime unqualified` 就是它自己的免责声明。
我在 17.7.11 上没修好（把 `__PLK_DATA_CONST` 的 vm size 撑大会变成 `Kernel instruction fetch abort`），最后换的 16.5。

**`failed to read boot nonce hash: secure boot level = …`**
ADT 里没有 `BNCH`。16.5 的 profile 写了 `["adt"."manifest_properties"."bytes"] "BNCH" = …`，但 `scripts/unixnu/devicetree.py:377` 把 `manifest-properties` 硬编码成空节点，配置被静默丢掉。改生成器让它吃 `platform.get('manifest_properties', {})`。

**`vnode_rele_ext: usecount -ve`**
`vfs_unmountall → dounmount(MNT_FORCE) → vflush → vnode_reclaim → vclean → vnode_update_identity` 对已经死掉的 vnode（`v_type = VBAD`）又 rele 一次。打印后 return 即可。

**`Halt/Restart Timed Out`**
有用户态进程调了 `reboot(2)`（唯一调用点 `bsd/kern/kern_xxx.c:157`）。用 `printf` + `EPERM` 拦掉。

**`offline scratch Data mount failed: 79`**
79 = `EFTYPE`。`native_owner_data_prepare()` 把 `copyout("apfs", …)` 写死，而卷是 HFS+，`apfs_mount` 直接 EFTYPE。要么加 `nx_use_hfs` 分支，要么别用 HFS+。
**注意**：如果你之前是改在构建树里、没进 `patches/xnu/series`，那么任何一次重编都会把它冲掉——这就是我撞它的原因。

**`initproc exited -- exit reason namespace 2 subcode 0x5`**
`subcode 0x5` 是 `ENOENT`，`owner[db=2 tz=2 zi=2 root=2 mobile=2]` 全是 2：Data 卷挂上了但是空的。要么种子没进去，要么 `data-persist` 模式不对（`NativeRamBlock::attachStore()` 只有 `native_ufs_store_mode() != 0` 才开持久窗口，否则每次从 RAM 种子起）。

**`data mount fail. 错误是 2`**
ENOENT 来自 UUID 对不上：`configs/nx769j_defconfig` 的 `CONFIG_XNU_OWNER_DATA_VOLUME_UUID` 必须等于种子的 `volume_uuid`。换了种子就要一起改，然后 `rm .config` 重新 defconfig。

**开机黑屏、无 panic、等一会才出苹果 logo**
ADT 里给了 `serial-number`，而且是短字符串。`IODTPlatformExpert::createSystemSerialNumberString()` 按 21 字节 Apple blob 解析：

```c
memcpy(SerialNo, serialNumber + 13, 8);
```

12 字节 ASCII 直接越界读，在 console 建立前 data abort，所以连 panic 都看不到。删掉这个属性即可（"关于本机"靠 `product-id`，不需要序列号）。

**`Kernel data abort`，`pc` 落在 `AppleCLCD::present`**
显示驱动越界。典型两种：`fCompose` 按画布行数分配、图层矩形却是面板坐标（每帧多写 44 行）；或者缩放映射采到了从没画过的区域。见"显示"一节。

---

## 三、Data 与存储

**卡在开机 logo，日志疯狂刷，没有 panic**
Data 挂上了但容器在反复校验。我们用 macOS runner 生成的 100 GiB APFS 种子就是这样；去掉持久化（`sheng-data-persist`）也无效。小米 14 那个仓库用的是 32 GiB HFSX，可以照它走。

**`Failed to create data directory at </private>: Code=45`**
`installcoordinationd` 在建 App 数据目录时打数据保护类，而 `kern_descrip.c` 的 `F_SETPROTECTIONCLASS`（`:4262`）/ `F_GETPROTECTIONCLASS`（`:4235`）**直接调 `VNOP_SETATTR`，绕过 `vnode_setattr`**，HFS+ 返回 `ENOTSUP(45)`。对非 APFS 直接 no-op。

**`tzinit[17] exit 30`**
没有可写的 Data 卷（官方 e5 文档里也记着这条）。修好 Data 卷后还会剩一个坑：`/private/var/db/timezone` 目录必须存在（`/usr/share/zoneinfo` 是指向它的符号链接），在内核挂载后用 `namei(OP_MKDIR)` + `vn_mkdir` 预建。

**`hdiutil: resize: failed. Invalid argument (22)`**
`-type UDTO` 的影像是不可 resize 的。改成先 `truncate` 一个稀疏文件，再 `hdiutil attach -nomount -imagekey diskimage-class=CRawDiskImage`。

**`hdiutil attach … failed - no mountable file systems`**
全零的稀疏文件里没有文件系统，加 `-nomount` 就不去探测了。

**`Volume on disk9 failed to mount because it appears to be an APFS Physical Store`**
`hdiutil attach` 的 plist 最后一项是物理存储（`disk9`），卷是 `disk10s1`，而且已经自动挂到 `/Volumes/OwnerData`。直接用那个挂载点，别自己 `mount`。

---

## 四、显示

**顶部一条红带（切到 1116×2480 原生画布后）**
扫描缓冲里还是 bootloader/console 留下的像素，没有图层覆盖的行就透出来。在驱动 `start()` 里对 `fPixels` 做一次 `bzero`。

**顶部一条细绿带**
不是我们的 bug。官方 `docs/zh/guide/debugging.md`「交接时的绿色条」写明：由 DarwinBoot 的 `DarwinEnter` 在 `ExitBootServices` 之后绘制，是跳转标记。XNU 侧覆盖一次就行。

**右侧 / 底部黑边**
图层矩形是面板坐标（最多 1116×2480），但缩放按整张画布（1179×2556）采样，右边 63 列、下边 76 行从没被画过，缩进来就是黑的。

**画面被裁掉一截（右边/底部内容缺失）**
`present()` 里的裁剪按面板尺寸算，而目标是 1179×2556 的画布：

```c
if (w > (int32_t)fWidth - dx) { w = …; }    /* 1116 */
```

改成按目标空间裁剪（`fFillMode ? nx769j_canvas_w : fWidth`）。

**`Kernel data abort`，`esr 0x96000007`，`pc` 在 `AppleCLCD::present + 0xe40`**
`fCompose` 分配不足：按画布 2436/2556 行分配，图层矩形却能到 2480，`memcpy` 每帧越界写约 198 KB，踩坏后面的 `IOMalloc` 对象（顺手把 `fRowMap` 也踩了），缩放循环就拿垃圾行号算出野地址。按 `max(画布行, 面板行)` 分配并钳制行号。

**设置里还是旧机型（改了 model 没用）**
`MGGetProductType()` 查的是 libMobileGestalt 的产品表，键是 `[adt.product.bytes] product-id` 那 20 字节，不是 `model`/`compatible`。另外改身份后 MobileGestalt 有缓存：`/private/var/containers/Shared/SystemGroup/systemgroup.com.apple.mobilegestaltcache/Library/Caches/com.apple.MobileGestalt.plist`。

---

## 五、GPU

**`ld: warning: ignoring file …/libNX769JGpu.a … unknown-unsupported file format ( 0x21 0x3C 0x61 0x72 …)`**
归档是 GNU ar 格式，Apple ld64 不认。用 `llvm-ar --format=darwin` 重打（`patch-gpu-ar-format.py`）。

**链接时报 `undefined symbol: _nx769j_gpu_publish` / `publishReport`**
发布层那几个 `.cpp` 没进归档。要么把它们加进 `sources`，要么在 `GpuKernelStubs.cpp` 提供弱桩。要注意发布层还会引用 `iokit_physical_descriptor_close_notify`（需要 XNU 的 `gpupool-device-pager-close` 补丁），我们是用一个返回 `KERN_FAILURE` 的实现顶上的。

**`nx769j_gpu_start` 只有弱符号，内核里没有 GPU 代码**
先确认归档真的被链进去了。`ld` 只看 xnu 对象时间戳，改 `package/` 下的源码不会触发重链：

```bash
rm -f out/nx769j/ios-16.5-20F66/nx769j/tree/build/xnu/ios-obj/DEVELOPMENT_ARM64_BCM2837/mach.development.bcm2837.unstripped
```

然后用 `llvm-nm` 在 `mach.development.bcm2837.unstripped` 里数 `nx769j_gpu` 符号个数。

**阶梯里 `smmu=skip` / `gpu=skip`**
不是映射失败，是 `GPB_SKIPPED_PREREQ`：CX 电源域还没上电（`cx_gdscr` 的 bit31 是 0）。先跑 mode 3。

**`smr-valid 0`（但 `smr` 读到 `0x80000005`）**
时序问题。`readBack()` 在 `Ready` 之后才读，那时可能被清了。要确认就在 Attach/VmAttach/Map 三个点各读一次（我们加过 `smr-history` 探针，三点都是 `0x80000005`）。

**`mismatch 1`，但打印的 `cbar` 和期望一致**
严格比对（`ArmSmmu4KEncodeContext`）和读回时序的差异，不影响功能。

**`publish -> 0` 但没有 `clients opened`**
插件没被加载。看三件事：payload 里有没有 `kernel.macho.gpuaddon`、boot-arg 有没有 `sheng-gpu-addon=1`、`/private/var/ngpu/addons/NativeAdrenoMetal.bundle` 在不在、trust cache 里有没有它的 cdhash。我们目前就卡在这一步（`files 6 written 6` 说明写进去了，但没客户端连）。

---

## 六、CI / 构建

**`The configuration 'macos-14-arm64-us-default' is not supported`**
GitHub 下线了 macos-14，用 `macos-26`。

**`remote: Repository not found. / fatal: repository 'https://github.com/mesa3d/mesa/' not found`**
runner 的全局 git 配置会给 github.com 的请求自动加 token，访问别人的仓库就 401/404，然后 git 试图弹用户名（没 tty）。先

```bash
git config --global --unset-all url.https://github.com/.insteadOf
git config --global --unset-all http.https://github.com/.extraheader
```

Mesa 改从 `gitlab.freedesktop.org/mesa/mesa.git` 匿名拉（同一个 pin `85fda3b3…` 验证过）。

**`Recorded Mesa patch sequence differs: patches/mesa/…`**
`build-turnip-darwin.py` 会按逆序 `git apply --reverse` 撤 24 个补丁来重建上游树，所以工作树必须是**已打过补丁**的状态。CI 里先按 `scripts/data/adreno-compiler-inputs.json` 的 `pins['patches']` 逐个 `git apply`。

**`error: can't open patch 'unixnu/patches/mesa/…'`**
在 job 里用了相对路径，`git -C mesa-work apply unixnu/…` 会把路径解析进 mesa 仓库。用 `.resolve()` 或 `$GITHUB_WORKSPACE` 绝对路径。

**`meson.build:1141:2: ERROR: … One of Python (3.x) packaging or distutils module is required`**
venv 里缺 `packaging`。装 `packaging setuptools wheel mako pyyaml meson ninja`。

**`error[E0463]: can't find crate for 'core'`**
`build-nx769j-metal.sh` 用 `cargo +1.98.0`，target 必须加在**那个 toolchain** 上：`rustup target add --toolchain 1.98.0 aarch64-apple-ios`。

**`Unrecognized if-no-files-found input. Provided: never`**
只接受 `warn`/`error`/`ignore`。

**`ArmDTPlatform: deployment (2, 1114112), expected (2, 1049856)`**
构建内核时 shell 里残留了 `UNIXNU_XNU_ARCH` / `UNIXNU_IOS_VERSION`（GPU 归档构建要用），导致 `check_object()` 用错部署目标。内核构建前 `unset`。

**`.vroot` 找不到，`manifestStatus = 5`、`windows = 0`**
数据对象名必须是 `OS.vroot` / `SystemOS.vroot`（`NativeUfs.cpp:2050` 用 `snprintf("%s.vroot")`）。

**`root preparation failed phase=1`**
owner policy 没用本机卷 UUID 重新签。跑 `scripts/make-root-policies.py --image … --uuid OS=… --uuid SystemOS=…`。

**`AMFI: No PMGR? @ConfigurationSettings.cpp:152`**
`scripts/patch-amfi-no-pmgr.py kernel.macho`。**每次重编内核都要重打**。

---

## 七、刷机与救砖

**fastboot 里 `flash` / `boot` 全返回 `unknown command`**
这台机器的 fastboot 被砍了，只能走 9008 + fh_loader。

**`{ERROR: XML not formed correctly. Expected a < character at loc 0}`**
多半不是 XML 的问题：`--power=reset,1` 之后设备回到 Sahara，下一次刷之前必须重跑 `QSaharaServer.exe -p \\.\COM7 -s 13:prog_ufs_firehose_sm8650_ddr.elf`。

**读分区读到 0 字节 / `short read`**
读要用 `<read filename=… physical_partition_number=… start_sector=… num_partition_sectors=… SECTOR_SIZE_IN_BYTES="4096" />`，不是 `<program>` 加 `--convertprogram2read`。输出文件写在 fh_loader 的 cwd，不是 `--search_path`。

**刷完变砖：两个槽都 `slot-unbootable: yes`，只能进 fastboot**
GPT 的备份表被清了（`alt_lba=0`、`last_usable=0`）。用之前的备份 `gpt-before1.bin` / `gpt-before2.bin` 写回 PrimaryGPT（LUN1/LUN2），再复位。`misc`、`devinfo`、`parameter`、`frp`、`uefivarstore` 都不是槽状态载体，别在那上面浪费时间。

**`hdiutil` / macOS 相关的构建报错**
macOS 专属步骤（`hdiutil`、`diskutil`、`xcrun`、`codesign`）在 Linux 上没有替代品，只能上 runner 或借 Mac。
