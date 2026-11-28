# 开发笔记：把 iOS 装进红魔 9 Pro

这份笔记按时间顺序记了整条路：每一步当时看到什么、怎么想的、最后改了什么。写它的原因很直接——我在排 panic 的时候，最想要的就是别人这样一份东西。

如果你只想知道"这个 panic 是什么意思"，去看 [troubleshooting.md](troubleshooting.md)。想理解为什么，留在这页。

---

## 0. 环境

Windows 11 上装 WSL2（Ubuntu 24.04），8 核 16 GB。因为 GitHub 直连不稳，所有 git 请求走镜像：

```bash
git config --global url."https://ghfast.top/https://github.com/".insteadOf https://github.com/
```

工具链用 UniXNU 自己的：

```bash
python3 scripts/linux/setup-toolchain.py -j 6
```

装到 `/opt/unixnu-linux`，其中 clang 是打过补丁的 clang-24，只保留 arm64 target。这点很重要：**不要给它加别的前端**，也不要 `export CLANG_BIN`，否则构建 UEFI 时会报 `CLANGPDB tool missing`。

四个仓库必须放在同级目录（`unixnu` 的 `-D` 参数按相对路径解析）：

```
~/unixnu/UniXNU                      共享工具链和补丁
~/unixnu/UniXNU-sm8550-common        SoC 资源（SM8650 寄存器图和它一致）
~/unixnu/UniXNU-NX769J               本仓库
~/unixnu/uefi-sheng                  Mu-Silicium 检出，编 UEFI 用
```

---

## 1. UEFI 预检：6 个报错，4 个是真问题

`./unixnu build firmware` 之前要过一遍 `scripts/check-nx769j-firmware.py`。第一次跑出来 6 条错，逐条看：

1. **"缺少 `Include/RAW.inc`"** —— 假警报。上游 `nx729jPkg` 里有这个文件，装的是一堆 `FILE FREEFORM` 面板 XML；本包 `nx769j.fdf:84` 只 include 了 `APRIORI.inc`/`DXE.inc`/**`RAM.inc`**。检查器写死了三件套，改成"FDF 里 include 到的每个文件都必须存在"。
2. **"缺少 UniXNU 模块"** —— 假警报。`check_modules()` 用纯文本在 FDF 里搜模块名，但模块都在 `!include` 的 `.inc` 里。加了个递归展开 `expanded_body()`，深度限 4 层。
3. **`HobLib` 缺失** —— 真问题。`UniXNURamDiskDxe.inf` 的 `[LibraryClasses]` 要 `FdtLib` 和 `HobLib`，`nx769j.dsc` 里只有前者，补一行：

   ```
   HobLib|MdePkg/Library/DxeHobLib/DxeHobLib.inf
   ```

4. **`SiliciumPkg/Common.fdf.inc` 找不到** —— 真问题。文件实际在 `Silicon/Silicium/SiliciumPkg/`，靠 `PACKAGES_PATH` 解析。加了 `resolve_include()`：依次试 `base/name`、`uefi/name`、`uefi/Silicon/Silicium/name`，再 rglob 兜底。

修完 0 错，`SILICIUM_UEFI.fd` 3,145,728 字节（正好 0x300000），sha256 `dcd5509d…`。

**这里有个方法论**：检查器报的错不一定都是设备的问题。先判断"是检查器假设错了，还是设备真缺东西"，比闷头改配置省时间。

---

## 2. boot.img 装 payload：三次尝试，全被一句话打回

UEFI 起来了，但屏幕上只有 `no boot entry found`。

我试了三种卷格式往 `boot_b` 里塞 payload：

1. 纯 FAT32 super-floppy —— 失败
2. MBR + 一个 FAT32 分区 —— 失败
3. 上面再加 `EFI/BOOT/BOOTAA64.EFI` —— 还是失败

三次都刷写成功（`{SUCCESS}`），上机都是同一句话。

后来去翻源码，这句提示出自 `package/UniXNUPkg/Library/UniXNULib/Config.c:1590`：

```c
AsciiStrCpyS (Config->Notice, sizeof (Config->Notice), "no boot entry found");
```

它只在整个配置加载流程走到"所有卷都读不出 `/EFI/UniXNU/unixnu.toml`"这条路上才会出现。也就是说，**卷根本没挂上**，跟启动项、跟 Bds 都没关系。

而"能进菜单"这件事误导了我很久：`UniXNUDxe` 是用 `FindApplication()` 从**固件卷**里加载 `UniXNU.efi` 的，所以菜单能出来，不代表我们的 payload 卷可读。

真正的两个原因：

- **ABL 忽略 `boot.img` 的 ramdisk 段**。它在 GKI 模式下把 `vendor_boot` 的 vendor ramdisk 当 initrd 交给 UEFI。我加了个探针读物理地址，读到 `len 0xA6F000`、头部 `184C2102` —— 明显不是我们的 FAT 卷。所以 payload 必须用 `./unixnu vendor_boot --ramdisk` 重新打进 `vendor_boot_b`。
- **`mRamBase` 指的内存在 UEFI 里会被覆盖**。第一次换对 ramdisk 后，探针读到长度对了（`0x4F05400`），但内容是垃圾。改成自己拷一份：

  ```c
  mSourceBytes = (UINTN)(End - Start);
  mCopyBuffer  = AllocatePool (mSourceBytes);
  CopyMem (mCopyBuffer, (VOID *)(UINTN)Start, mSourceBytes);
  mRamBase = mCopyBuffer;
  ```

修完这两个，内核第一次跑起来，屏幕开始滚寄存器。

---

## 3. 第一次进内核就 panic：prelink 空洞

```
Unexpected fault in kernel static region
at pc 0xfffffffd00789b8b   lr 0xfffffffd00789b89
esr: 0x96000007
far: 0xfffffffd006a051e
```

`esr 0x96000007` 拆开：EC=0x25（same-EL data abort），DFSC=0b000111（translation fault，level 3），WnR=0（读）。翻译成一句话：**读了某个没有映射的地址**。

xnu 里这个 panic 的判据在 `osfmk/arm64/sleh.c:1791`：

```c
if (fault_addr >= gVirtBase && fault_addr < static_memory_end) {
    panic_with_thread_kernel_state("Unexpected fault in kernel static region\n", state);
}
```

也就是说，地址落在内核静态区里，却没有页表项。

把 kernel.macho 的段表打出来：

```
__PLK_DATA_CONST  0xfffffff005ca0000 + 0x364000   → 结束于 0xfffffff006004000
__PRELINK_DATA    0xfffffff006adc000 + 0x154000   → 起于 0xfffffff006adc000
```

中间空了 **11.4 MB**。`far = 0xfffffff006a051e` 正好掉在里面。

原因：我们的内核比真机 kernelcache 胖了 0x820000，`slide = -0x1000000` 把 kext 段整体下移，段与段之间就露出了没映射的空隙。而 `prelink.log` 自己写着：

```
Experimental candidate: 51507200 bytes; executable bytes unchanged; runtime unqualified
```

`runtime unqualified` —— 工具早就说了它不保证能跑。

我试过把 `__PLK_DATA_CONST` 的 vm size 撑大盖住洞：内核不再报这个 panic 了，改成 `Kernel instruction fetch abort`（`pc 0xffffff0045e1d98`）。说明假设只对了一半。

**17.7.11 这条路我放弃了**，换 16.5。

---

## 4. 16.5：卡在"已经 bootstrap 过"

```
unixnu: kernel bootstrap did not produce a usable Kernel.framework
```

看了 `scripts/unixnu/kernel.py:226` 的 `build()`，它的判据是 `startup.o.json` 存在 + Kernel.framework 头齐全。问题是**编译失败也会留下这两个文件**，于是第二次跑直接跳过编译，然后失败，永远卡住。

删 `startup.o` 和 `startup.o.json` 能过，但每次都要删，很蠢。真正的答案是：**每个对象都要有对应的 `.o.json` 编译记录**，而生成它的脚本必须通过 `CCACHE` 变量注入：

```bash
export CCACHE="python3 /root/unixnu/UniXNU-NX769J/scripts/compile-records.py"
```

`MakeInc.def` 里每个对象都过 `$(CCACHE) $(CC)`，不设这个变量就一个 `.o.json` 都不生成，然后网关永远认为"没 bootstrap"。

---

## 5. boot nonce：ADT 里少了 BNCH

```
failed to read boot nonce hash: secure boot level = %#llx: %d
```

这句话在 xnu 源码里搜不到（只有 `osfpm/arm/model_dep.c:470` 一句模糊的 `secure boot?`），说明是 prelink 进来的 kext 打的。

翻 profile 发现 16.5 的 `profile.toml` 明明写了：

```toml
["adt"."manifest_properties"."bytes"]
"BNCH" = "e5f69308…"
"boot-manifest-hash" = "0e85ab6b…"
```

但 `scripts/unixnu/devicetree.py:377` 把 `manifest-properties` 硬编码成空节点，只合并 `[adt.chosen]`。改法：让 `node('manifest-properties', platform.get('manifest_properties', {}))` 真正吃配置。

**教训**：profile 里写了不等于生效。生成器和 profile 之间有一层合并逻辑，出问题先看合并，再看值。

---

## 6. 根卷：`.vroot` 名字和 UUID 都得对

OS/SystemOS 两个卷的签名窗口要自己生成：

```bash
./unixnu build userdata --ipsw 20F66.ipsw      # Linux 上就能跑，产出 8.36 GB
scripts/make-root-policies.py --image … --uuid OS=… --uuid SystemOS=…
```

两个坑：

1. **`.vroot` 数据对象名必须是 `OS.vroot` / `SystemOS.vroot`**。`NativeUfs.cpp:2050` 用 `snprintf("%s.vroot")` 拼名字，错了就找不到洞，清单 `manifestStatus = 5`、`windows = 0`。
2. **owner policy 必须用本机卷 UUID 重新签**，否则 `root preparation failed phase=1`。

签完还会撞 `AMFI: No PMGR? @ConfigurationSettings.cpp:152`，用 `scripts/patch-amfi-no-pmgr.py kernel.macho` 处理。这个脚本是内容定位（搜字符串再算 VA），所以内核变胖也不会打错位置——但它**不幂等**，第二次跑会报 `Expected one lookup of the AMFI service name, found 0`，那是假警报。

---

## 7. 进 userland 后的一串小炸

- **`vnode_rele_ext: usecount -ve`**：调用栈是 `vfs_unmountall → dounmount(MNT_FORCE) → vflush → vnode_reclaim → vclean → vnode_update_identity`，对已经死掉的 vnode（`v_type = VBAD`）又 rele 一次。改成打印后直接 return。
- **`Halt/Restart Timed Out`**：有用户态进程调 `reboot(2)`（唯一调用者 `bsd/kern/kern_xxx.c:157`）。用 `printf` + 返回 `EPERM` 拦掉。
- **`tzinit[17] exit 30`**：= 没有可写的 Data 卷。官方 e5 的文档里也记着同一条。

---

## 8. Data 卷：从 APFS 到 HFS+ 的弯路

一开始拿的是 nx729j 的 32 MiB APFS 种子（286,800 B，卷 UUID `C76C5309…`）。能挂上，但 `owner[db=0 tz=20 zi=20 root=2 mobile=0]` 一路 `ENOTDIR`，逐个修：

- `mount` 的 data 必须**以 8 字节设备路径指针开头**（`vfs_syscalls.c:1332` 的 `copyin(fsmountargs, &devpath, 8)`）。
- 挂载后自检按 `nx_use_hfs ? "hfs" : "apfs"` 比较，原来写死 `apfs` 直接 EINVAL。
- 建目录要用 `VATTR_SET(va_type, VDIR)`，把 `S_IFDIR` 塞进 `va_mode` 会让 HFS+ 造出 type 3 的坏条目。

试过的死路：tmpfs（iOS 没注册，`ENODEV`）、mkapfs 造的 APFS 容器（128 MiB / 256 MiB / 1 GiB 全部 `ENOENT`，apfsck 干净也没用）、1 GiB 介质套 32 MiB 容器（APFS 不会自动扩容，一直 `ENOSPC`）。

最后用 **HFS+ 1 GiB**（`mkfs.hfsplus -v Data -b 4096`，种子 45,168 B）。驱动侧在 `NativeRamBlock.cpp` 的 `selectVolumeSeed()` 后面加 `fallbackVolumeSeed()`——HFS+ 不发布 UUID media，只能沿着 provider 链找已经 seed 过的 `NativeRamBlock`。

还有一个绕不过的：iOS 装 App 数据目录时打**数据保护类**，而 `kern_descrip.c` 的 `F_SETPROTECTIONCLASS`（`:4262`）/ `F_GETPROTECTIONCLASS`（`:4235`）**直接调 `VNOP_SETATTR`，绕过了 `vnode_setattr`**，HFS+ 返回 `ENOTSUP(45)`。用户看到的是 `Failed to create data directory at </private>: Code=45`（来自 `installcoordinationd`）。改法是对非 APFS 直接 no-op。

最后一个缺口是 `/private/var/db/timezone` 目录缺失（`/usr/share/zoneinfo` 是指向它的符号链接），内核挂载后用 `namei(OP_MKDIR)` + `vn_mkdir` 预建。

---

## 9. 服务链：一条 `logd` 让我多花了一晚上

进到 userland 之后，SpringBoard 一直不 exec。排查过程：

1. 先禁了 CommCenter 三件套（内核写 `/private/var/db/com.apple.xpc.launchd/disabled.plist`，root 所有）。
2. `mediaserverd` 等 22 个守护起不来，因为它们依赖没驱动的硬件。
3. 顺手把 `com.apple.logd` 也禁了 —— **这就是错的**。

结果是 launchd 的 boot task 队列堵住，SpringBoard 永远等不到。恢复 `logd` 之后立刻 spawn。

教训写在这里：**`logd`、`watchdogd` 这类 boot task 不能动**，哪怕它们刷日志很烦。要安静就改日志级别，别禁服务。

---

## 10. mobileactivationd：手写一个替身

官方方案（`docs/zh/devices/opi5plus.md:370`）用 bindfs union 把 payload 目录盖到 `/usr/libexec`，替身返回 `ActivationState=Activated`。内核侧开关是 `native_bindfs_boot_mount = 1`，绕过 entitlement（`kern_exec.c:7060` 已经有 extern）。

麻烦在于本机没有 iOS SDK。最后的做法是**自包含 ObjC**：自己写 `.tbd` 桩、用 `ld64.lld-18` 加 `-undefined dynamic_lookup` 链。中途踩过：

- `-fuse-ld` 选错、缺 `-platform_version`
- TAPI 不认 `objc-metaclasses`，得手写 `.tbd` 段
- `___CFConstantStringClassReference`（最后改用 `stringWithUTF8String`）
- `_objc_empty_cache`（objc 在独立的 `/usr/lib/libobjc.A.dylib`，干脆自带 `char _objc_empty_cache[64]`）

cdhash `4de8d344…` 写进自建的 `bundle-nx.trustcache`（模块头 24 字节 = version2 + uuid16 + count，条目 24 字节 = cdhash20 + `02000200`），payload 用 `--owner-trust-cache` 绕过白名单。

---

## 11. 显示：红条、绿条、黑边，三个不同的问题

这一段花的时间比内核还多，因为三个症状看起来像一件事。

**红条**：把画布切成原生 1116×2480 之后，顶部出现一条红带。原因是扫描缓冲里还是 bootloader 和 console 留下的像素，没有任何图层覆盖的行就透出来。

**绿条**：官方文档 `docs/zh/guide/debugging.md` 里其实写了——"交接时的绿色条"由 DarwinBoot 的 `DarwinEnter` 在 `ExitBootServices` 之后绘制，用来标记跳转前的位置。所以它是加载器的标记，必须在 XNU 侧覆盖。在驱动 `start()` 里对 `fPixels` 做一次 `bzero` 就没了。

**黑边（第一次）**：改用"满屏缩放"（逻辑画布 1179×2556 缩到面板 1116×2480）后，右侧 63 列、底部 76 行是黑的。算一下就知道：图层矩形是**面板坐标**，最多到 1116×2480，而缩放采样按整张画布走，`fColMap[x]` 最大 1160、`fRowMap[y]` 最大 2555，采到的是从没画过的区域。

**黑边（第二次）**：把映射改成 1:1 之后仍然右侧/底部被裁。这次是真 bug：

```c
if (w > (int32_t)fWidth - dx)  { w = (int32_t)fWidth - dx; }   /* 1116 */
if (h > (int32_t)fHeight - dy) { h = (int32_t)fHeight - dy; }  /* 2480 */
```

目标缓冲是 `fCompose`（1179×2556），裁剪却按面板尺寸算，右边 63 列、下边 76 行永远不被写。改成按目标空间裁剪（`fFillMode ? nx769j_canvas_w : fWidth`）之后，画面才真正铺满。

**还有一次踩得更狠**：`fCompose` 只按画布行数分配，但图层矩形是面板坐标，`memcpy` 每帧往缓冲末尾多写 44 行（约 198 KB），把后面的 `IOMalloc` 对象踩坏。`bzero` 改变堆布局之后，溢出的正好是 `fRowMap`，缩放循环于是拿垃圾行号算出 8 GB 外的地址：

```
pc 0xfffffff0079ec02c  esr 0x96000007  far 0xfffffff01e07fda34
```

反汇编一看，pc 落在 `AppleCLCD::present + 0xe40`，就是那条 `ldr w10, [x11, x10, lsl #2]`。修法是给缓冲按 `max(画布行, 面板行)` 分配，并在拷贝时钳制行号。

---

## 12. 机型伪装：product-id 才是开关

想从 iPhone X（`iPhone10,3` / D22AP）换成 iPhone 14 Pro（`iPhone15,2` / D73AP），机制在 `scripts/unixnu/devicetree.py:419`：`board.toml` 的 `[payload.adt]` 可以覆盖 `/product`、`/defaults`、`/options`、`/buttons` 四个节点。

真值不能编，从 iPhone 14 Pro 的 16.5 IPSW 里取。`Firmware/all_flash/DeviceTree.d73ap.im4p` 不是 FDT，是 **DER 包着的 LZFSE 流**；解开之后是 Apple 的 EDT 记录格式（`name[32]` + u32 size，最高位表示 syscfg 引用 + value），按"名字命中 + 边界校验"提取，绝不猜。

拿到的关键值：

```
target-type=D73   target-sub-type=D73AP   model=iPhone15,2
product-name=iPhone 14 Pro   artwork-device-subtype=2556
wifi-chipset=4387   baseband-chipset=mav22   graphics-featureset-class=APPLE8
product-id = d3b5ffca33e4604460655adfd77fdfa4757e7e93   (20 字节)
```

第一次改完只有 `compatible` 生效，设置里还是 iPhone X。原因：`MGGetProductType()` 查的是 libMobileGestalt 的产品表，索引就是那 20 字节 `product-id`，profile 里默认是 iPhone X 的 `fd079b29…`。补上 `[adt.product.bytes] product-id` 之后，"关于本机"也同时好了。

顺带踩了一个大坑：想给 ADT 加 `serial-number`，写了 12 字节 ASCII，结果**开机黑屏、没有 panic**。原因是 `IODTPlatformExpert::createSystemSerialNumberString()` 按 21 字节 Apple blob 解析：

```c
memcpy(SerialNo, serialNumber + 13, 8);
memcpy(&SerialNo[8], serialNumber, 3);
```

从 `+13` 读越界，在 console 建立之前就 data abort。所以别乱加序列号，删掉最安全。

---

## 13. GPU：十级阶梯

`package/gpu/GpuPower.cpp` 用 boot-arg `nx769j-gpu=N` 分级上电，默认 0 关闭。每一级都要上机看读数，不能跳。

| 级 | 做什么 | 关键读数（真机） |
| --- | --- | --- |
| 1 | 只读快照 | `map 1f`（5 个窗口全映射）、`gcc=ok cc=ok`、CX 电源域关闭 |
| 2 | GCC AHB 时钟 | `cfg_ahb 0x3` |
| 3 | CX GDSC + AHB + SMMU 时钟 | `smmu=ok`、`scr0 0x0020d406`、`id0 0x4c017e18`（24 SMR）、`id1 0x40000016`（22 CB） |
| 4 | GMU 的 4K SMMU 上下文 | `step 7 status 0`、`smr 0x80000005`、`s2cr 1`、`cbar 0x1f300` |
| 5 | GMU 时钟树 + HFI 表 | 读表 |
| 6 | PLL / hub / GMU 时钟 | `lock-polls 2 rcg-polls 2/1 pll1 e0000005/1 hub 505 gmu 303` |
| 7 | GMU 冷启动 + HFI | `cm3 1`、`hash 1`、`hfi protocol 8 stage 8 acked c6 fw-error 0` |
| 8 | GX 上电 + HFI 投票 | `gx-gdscr 80222000`、`RBBM_STATUS 0x1`、`GBIF_HLT 0` |
| 9 | CP_INIT | `CP IT WRITE 85c750 fence 2`，CP 真执行了一条写内存 |
| 10 | zap | `zap init 0/0 mem-setup 0/0 relocate 1 auth 0/0` |
| 11 | 发布 accelerator | `publish: submit 0 timer 0 ias N va … -> 0`，`AGXAccelerator` 注册 |

中间有两次"假阳性"值得记：

- `smr-valid 0` 读了两次都是 0，加了个三阶段采样探针（Attach/VmAttach/Map 各读一次），结果全是 `0x80000005` —— VALID 一直在，之前读到 0 是时序问题。
- `mismatch 1` 一直报 CBAR 不符，但同一行打印的 `cbar 0x1f300` 和 kit 期望一致，带容差的校验也过。属于严格比对和读回时序的差异，不影响功能。

`porting.toml` 里原本记着"CP 卡在 CCU flush、RBBM_STATUS 0x00800005"，在 GMU 冷启动通了之后这个现象再也没出现过——原来的结论是错的方向。

---

## 14. GPU 用户态插件：CI 里编，本地打

内核能发布之后，卡在"没有客户端连上来"。原因很简单：`NativeAdrenoMetal.bundle` 根本不在 payload 里，Metal 找不到插件只能软渲染。

这份插件需要 macOS + Xcode（`xcrun --sdk iphoneos`、`llvm-as`、`glslc`、Rust `aarch64-apple-ios`），Linux 上编不了。于是用 GitHub Actions 的 `macos-26` runner。

踩过的四件事：

1. `macos-14` 已经被 GitHub 下线，报 `The configuration 'macos-14-arm64-us-default' is not supported`，换 `macos-26`。
2. `actions/checkout` 给 runner 全局 git 配了"给 github.com 请求加 token"，导致拉 mesa 时带着本仓库 token 去访问 `mesa3d/mesa` → 404 → 再弹用户名（无 tty）。解法：先 `git config --global --unset-all url.https://github.com/.insteadOf`，Mesa 改从 `gitlab.freedesktop.org` 匿名拉。
3. `build-turnip-darwin.py` 会校验 `.cache/mesa-work` 的补丁序列（它按逆序 `git apply --reverse` 撤补丁来重建上游树），所以 CI 里必须**先打上 `pins['patches']` 的 24 个补丁**再编译。
4. macOS 的 clang/ld 默认不加 ad-hoc 签名，没 `LC_CODE_SIGNATURE` 就没有 CDHash。补一步 `codesign --force --sign -`，再把 CDHash 写进 `cdhashes.json` 给打包脚本用。

跑通之后产物：`NativeAdrenoMetal` 21,820,112 B、`libvulkan_freedreno.dylib` 17,345,664 B、`vktest` 102,976 B、`mtltest` 199,456 B。

本地打包链：`make-nx769j-gpu-addon.py` 生成 `NGPUADD2`（每文件带路径、模式、原始大小、压缩大小），DarwinBoot 读 `kernel.macho.gpuaddon` 填 ADT 的 `GpuAddon` 槽，内核 `native_gpu_addon_prepare()` 把它铺到 `/private/var/ngpu`，再 bindfs（`MNT_RDONLY | MNT_UNION`）叠到 `/System/Library/Extensions` 等三个位置。

现在卡在：`files 6 written 6` 说明文件写进去了，但 `clients opened` 还是 0。下一步查挂载和 trust cache。

---

## 15. Data 卷现状：100 GiB APFS 卡 logo

用 macOS runner 生成官方的 100 GiB APFS 种子（`DBRDISK1` 打包，1,024,144 B，卷 UUID `A4392F36-…`），第一版启动报 `data mount fail. 错误是 2`（ENOENT）——因为 `configs/nx769j_defconfig` 里 `CONFIG_XNU_OWNER_DATA_VOLUME_UUID` 还是旧种子的 `C76C5309…`。

改对 UUID 之后不 panic 了，但卡在开机 logo，日志疯狂刷（刷到没法拍照）。去掉持久化（`sheng-data-persist`）还是卡，所以不是脏页；很可能是 APFS 容器校验在空卷上反复重试。

小米 14 那个仓库用的是 **32 GiB HFSX**，不是 APFS。下一步打算照它走。

---

## 16. 救砖

刷错 `boot_b` 之后的表现：两个槽都 `slot-unbootable: yes`，只能进 fastboot（而 fastboot 又刷不了任何东西）。

排查过 `misc`、`devinfo`、`parameter`、`frp`、`uefivarstore`，都不是槽状态载体。`nx9008 --check` 也被 `pending recovery/reset command in misc` 和 `device digest mismatch for abl_b` 挡住。

真正坏的是 **LUN1/LUN2 的 GPT**：`alt_lba=0`、`last_usable=0`，备份 GPT 被清空了。用之前备份的 `gpt-before1.bin` / `gpt-before2.bin` 写回 PrimaryGPT 之后，设备恢复。

关键是 firehose 的使用方式：

```
QSaharaServer.exe -p \\.\COM7 -s 13:prog_ufs_firehose_sm8650_ddr.elf
fh_loader.exe --port=\\.\COM7 --memoryname=ufs --noprompt --sendxml=gpt.xml --search_path=.
fh_loader.exe --port=\\.\COM7 --memoryname=ufs --noprompt --power=reset,1
```

- `--power=reset,1` 的 `,1` 不能省。
- 报 `XML not formed correctly` 通常不是 XML 的问题，是目标还在 Sahara 没进 firehose——复位之后必须重跑一次 `QSaharaServer`。

---

## 17. 工程上的几条总结

1. **先验证"是不是我们的代码在跑"**。pc 地址、字符串、日志都能造假象；改完内核先 `strings`/`llvm-nm` 确认产物真的变了。
2. **补丁要进 series，不要留在树里**。我吃过一次亏：HFS+ 支持只改了 `tree/.cache/xnu-work`，一次重编从补丁重铺，改动全丢，直接 panic 79。
3. **`ld` 只看 xnu 对象**。改 `package/` 下的驱动后必须删 `mach.development.bcm2837.unstripped`，否则你测的是旧内核。
4. **假警报要认出来**。`Expected one lookup of the AMFI service name, found 0`、`runtime unqualified`、`smr-valid 0` 都是这类——它们不代表坏，但会让你往错的方向查。
5. **一次只改一个变量**。红条/绿条/黑边三个症状混在一起的时候，我浪费了两天。
