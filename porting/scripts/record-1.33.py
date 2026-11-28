#!/usr/bin/env python3
"""Append section 1.33 to porting/records/nx769j.md (UTF-8, idempotent guard).

Run inside WSL:  python3 /mnt/d/9pios/porting/scripts/record-1.33.py
"""
from pathlib import Path

RECORD = Path('/mnt/d/9pios/porting/records/nx769j.md')
HEADING = '## 1.33 机型身份 product-id 与 14 Pro 画布（2026-11-26 晚）'

TEXT = HEADING + '''

上一轮（§1.32）只往 ADT 的 `root` 与 `product` 写了字符串/整数键，用户态仍然报
iPhone X。根因在 OS profile 里还有一条 20 字节的 `product-id`：

```
os-profiles/ios-16.5-20F66/profile.toml:266-270
# MGGetProductType() looks this 20-byte id up in libMobileGestalt's product
# table; without it every client that switches on the product type sees an
# unknown device.
["adt"."product"."bytes"]
"product-id" = "fd079b298144a7deb4d7c87fef3eb474d8f0e7eb"   # D22AP / iPhone X
```

`MGGetProductType()` 拿这 20 字节去查 libMobileGestalt 内置的产品表，查到什么就是
什么设备；只改 `product-name`/`compatible` 不会影响这条查询。真机 D73AP 的值来自
§1.32 从 `DeviceTree.d73ap.raw` 抽出的 EDT 记录（偏移 0x35eac）：

```
[adt.product.bytes]
product-id = "d3b5ffca33e4604460655adfd77fdfa4757e7e93"
```

写入 `board.toml`（在 `[payload.adt]` 之前，深合并覆盖 profile 的同键值）。校验
payload 内 ADT（15,420 B）：`product-id d73ap` 命中 1 次、旧值 0 次，`D73AP` 2 次、
`iPhone15,2` 1 次、`iPhone 14 Pro` 2 次、`iPhone X` 0 次、`APPLE8` 1 次。

## 显示几何

`package/display/SweetFramebuffer.cpp` 的逻辑画布默认值是 iPhone X 的 1125x2436，
UIKit 因此永远按 375x812 pt 排版，14 Pro 的状态栏与灵动岛不会出现。改成 14 Pro 的
1179x2556（393x852 pt @3x）：

```c
		/* iPhone 14 Pro geometry: 393x852 pt at 3x. */
		nx769j_canvas_w = 1179;
		nx769j_canvas_h = 2556;
```

面板仍是 1116x2480，所以用 `nx769j_canvas=fill`（/root/display-fill-canvas.patch 的
满屏缩放）把它等比缩下来：`span = 1179*2480/2556 = 1144` 列，左右各裁 17 列
（2.9%），圆角不变形。该补丁同时带三处必要的安全改动：

1. `fCompose` 按 `fComposeRows = max(canvas_h, fHeight)` 分配 —— 图层矩形是面板
   坐标系（`dy+h` 最大 2480），画布高 2556 时覆盖完整，不再越界；
2. 分配后 `bzero` 一次，未绘制的像素是黑而不是 kalloc 垃圾（顶部绿条就是后者）；
3. `if(fFillMode&&(uint32_t)(dy+y)>=fComposeRows)break;` 兜住任何越界行。

## 构建

```
./unixnu build kernel -D ../UniXNU-NX769J -j 8 --ipsw /root/ipsw/20F66.ipsw
kernel.macho sha256 63896dcf7216c33eb77df351ee8c29b0b92420ffe8dd42b623b400ee08bd681c
NX_DATA=/mnt/d/9pios/seed/hfs1g.dbr bash /mnt/d/9pios/porting/scripts/build-images.sh --skip-kernel
boot.img        md5 393fbeabb0d3b6a9d395e090a1de2f7e  80,576,512 B
vendor_boot.img md5 7ee5f2be73a7fb677fed1b66395d9523 100,663,296 B
```

注意：`unixnu build kernel` 只按 xnu 对象判断是否重链，改 `package/display`
（编进内核的 archive）后必须先删
`$O/tree/build/xnu/ios-obj/DEVELOPMENT_ARM64_BCM2837/mach.development.bcm2837.unstripped`，
否则拿到的是旧 kernel.macho。

payload 的 boot-args 现为：

```
native-ufs-root=1 launchd_unsecure_cache=1 sheng-aks=1 sheng-data-persist=2
sheng-data-reset=1 sheng-smp=1 armcpu-spi-ipi=1 allow-root-hash-mismatch=1
ssv-seal-broken=1 native-ownfs=hfs sheng-no-lc=1 nx769j_canvas=fill
```

## 待验证

* 设置-通用-关于本机 应显示 iPhone 14 Pro / 型号 iPhone15,2；
* 顶部状态栏按 14 Pro 布局，锁屏与状态栏出现灵动岛；
* 顶部绿条消失（bzero + 满屏缩放）；
* 若身份仍为旧值，先删 Data 卷里的
  `/private/var/containers/Shared/SystemGroup/systemgroup.com.apple.mobilegestaltcache/Library/Caches/com.apple.MobileGestalt.plist`
  （种子每次开机重建，通常不需要）。
'''


def main() -> int:
    body = RECORD.read_text(encoding='utf-8')
    if HEADING in body:
        print('section 1.33 already present, nothing to do')
        return 0
    RECORD.write_text(body.rstrip('\n') + '\n\n' + TEXT, encoding='utf-8')
    print('appended section 1.33, file is now %d bytes' % RECORD.stat().st_size)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
