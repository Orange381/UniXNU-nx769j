#!/usr/bin/env python3
"""Append the iPadOS 27 status section to the porting record, replacing any mojibake tail.

The record is shared with the Windows side, so this script keeps everything UTF-8 and
writes the section once: it truncates at the first '1.28' heading it finds, then appends
a freshly written copy.
"""
from __future__ import annotations

import pathlib

RECORD = pathlib.Path('/mnt/d/9pios/porting/records/nx769j.md')
MARKER = '## '

SECTION = """## §1.28 iPadOS 27（24A446）移植进度与硬阻塞（2026-11-25）

### 已完成
- 分支 `port/ipados-27`（基于 `port/ipados-17.7.11`），`os_profile = "ipados-27.0.1-24A446"`，arch 为 arm64e。
- **arch 系列 69 个补丁**全部通过 `git apply`（arm64e profile 自带 `patches/xnu-12377/`）。
- **soc 系列 2 个**改用 `soc:patches/xnu-12377/series`；`feeds.toml` 的 soc pin 提到
  `2dc650ca76ae38715cd0712e60a44b14fe251745`。
- **os 系列 4 个**：`zzz-boot-progress`、`darwin26-syscalls`、`darwin26-kpi`、`darwin26-shared-region`。
- 设备系列裁剪为 9 条功能性补丁 + `nx769j-ptrauth-3arg.patch`；诊断类补丁留在
  `port/ipados-17.7.11` 分支，等 27 能启动后再逐个复活（它们读 `struct vm_shared_region` 的
  私有成员，12377 已把该结构对 `osfmk/kern` 隐藏）。
- 内核首次真正编译通过，三处构建期适配：
  1. clang-24 不支持 4 参数 `__ptrauth(..., "authenticates-null-values")`；
     `nx769j-ptrauth-3arg.patch` 把 `OS_PTRAUTH_SIGNED_PTR_AUTH_NULL` 收成三参数。
  2. `CONFIG_XNU_NATIVE_AES=y` 必须显式写进 `configs/nx769j_defconfig`：arm64e 的
     `common.config` 没有它，而 `NATIVE_VIRTIO_BLOCK` 的门禁要求它。
  3. `scripts/unixnu/kernel.py` 原本硬编码 `DARWIN_TRIPLE='arm64-apple-ios17.0'` 与
     `UNIXNU_SDK_VERSION='17.0'`，与 27 的 `-mios-version-min=27.0` 冲突
     （`-Werror,-Woverriding-option`）；改为按 profile 的 `[os] ios_version/arch` 推导。

### 硬阻塞：27 的 OS/SystemOS 磁盘镜像 AEA 加密
```
unixnu: 043-68950-668.dmg.aea is AEA encrypted; decrypting it needs macOS /usr/bin/aea
```
- `./unixnu build userdata --ipsw /root/ipsw/24A446.ipsw` 在下载完 7.87 GiB 后停在这里，
  因此拿不到 27 的 OS/SystemOS 窗口，也就无法生成 12377 需要的逐卷签名清单。
- 12377 的 `scripts/build-sheng-source-storage.py` 要求
  `scripts/policies/<profile>/<OS|SystemOS>/{manifest.bin,verification.json,trusted-key.bin}`，
  并用 profile `[root] os_image_sha256 / os_volume_uuid` 校验；拿 16.5 的 policy 目录顶替只会得到
  `FileNotFoundError: .../OS/trusted-key.bin`。
- 试过 `# CONFIG_XNU_SOURCE_STORAGE is not set` 绕开：内核立刻报
  `The root-binding audit requires real owner-verified block crypto`，说明 arm64e +
  `NATIVE_VIRTIO_BLOCK` 路线必须走 source storage。该开关已回退。
- 结论：**27 的内核链接与镜像产出必须有一台 macOS**（跑 `./unixnu build userdata` 与
  `make-root-policies.py`），Linux 侧到此为止。

### 仍可在 Linux 侧推进
- 27 的 trust cache：从 `BuildManifest.plist` 提取 `StaticTrustCache` 与
  `Cryptex1,SystemTrustCache`（不依赖 AEA）。
- 27 的 ADT 身份三项：`chip_id`、`owned_memory_size`、`memory@80000000`，以及
  `root_match_volume_uuid = 2F8E6EED-68D5-4261-B8A3-12571BAA2DD4`。
- 16.5 的桌面成果保持可用：`port/ios-16.5`，安静版已刷在设备上。
"""


def main() -> None:
    text = RECORD.read_text(encoding='utf-8', errors='replace')
    index = text.find('## \u00a71.28')
    if index < 0:
        index = text.find('## \u00b61.28')
    if index < 0:
        # Windows appended a mojibake copy; cut at the replacement characters too.
        index = text.find('## \u697c1.28')
    if index >= 0:
        text = text[:index]
    if not text.endswith('\n'):
        text += '\n'
    RECORD.write_text(text + '\n' + SECTION, encoding='utf-8')
    print(f'record bytes: {RECORD.stat().st_size}')
    print(RECORD.read_text(encoding='utf-8').splitlines()[-1])


if __name__ == '__main__':
    main()
