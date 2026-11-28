#!/usr/bin/env python3
"""Append section 1.37 (GPU addon client allowlist) to porting/records/nx769j.md."""

from pathlib import Path

RECORD = Path('/mnt/d/9pios/porting/records/nx769j.md')

SECTION = """
## 1.37 GPU addon 的客户端白名单：两层过滤器把桌面进程全挡了（2026-11-28）

背景：11-27 晚出现「`NX769J GPU publish: … -> 0` 成功、`stage fc` 到位，但永远没有
`clients opened`」。`porting.toml:328-332` 记的 draw 挂死一度被怀疑是 GMU/HFI 缺启动序列，
先查插件交付路径后发现更前面的硬门：`addons/NativeAdrenoMetal.clients`。

### 证据链

1. 内核侧 `native_gpu_addon_install()` 正常：`NX769J addon: files 6 written 6 same 0 failed 0
   error 0`，三个 bindfs 挂载（Extensions / LaunchDaemons / wallpaper）也返回 0。
2. 但解包 addon 看 `addons/NativeAdrenoMetal.clients`，内容是 `['vktest']`，连 `mtltest` 都没有。
3. 溯源两层：
   - `scripts/make-nx769j-gpu-addon.py:104` 的 sanitizer 只保留 `kept`（打包进去的可执行文件：
     `NativeAdrenoMetal`、`libvulkan_freedreno.dylib`、`vktest`、`mtltest`）里的名字，
     传 `--clients backboardd` 会被静默丢掉；
   - `porting/scripts/build-images.sh:44` 更是写死 `--clients vktest`，所以最终只剩 `vktest`。
4. 插件侧 `NativeAdrenoMetalPlugin.mm` 用 `.clients` 做 `requested()` 的硬门（这一版没有
   `.publish` 兄弟文件的调用点），所以名单不对 = 桌面永远拿不到设备，与 GMU 是否起来无关。

### 修改

- `scripts/make-nx769j-gpu-addon.py`：默认名单改为
  `backboardd,SBRendererService,PosterBoard,iconservicesagent,Preferences,MobileSlideShow,vktest,mtltest`
  （对齐 houji 的 13 个 UI 进程里与我们用户态相关的那批）；sanitizer 改为「去空白、
  去重、拒绝含 `/` 或 `.bundle` 的项」，不再按 `kept` 过滤。
- `porting/scripts/build-images.sh`：`--clients` 改为可由 `NX_GPU_CLIENTS` 覆盖，默认即上面 8 个。

### 验证

解包新 addon：`clients -> ['backboardd','SBRendererService','PosterBoard','iconservicesagent',
'Preferences','MobileSlideShow','vktest','mtltest']`；
`payload.json` 的 `gpu_addon_sha256` 从 `b873e9a9…` 变为 `651d3101…`（确认 payload 真的换了内容）。

### 新镜像（待设备可用时首刷）

| 文件 | 大小 | sha256（前 16） |
|---|---|---|
| `boot.img` | 80,576,512 | `ceebb24d489918bf` |
| `vendor_boot.img` | 100,663,296 | `9d90f32ceb23df85` |

构成：内核 `af50450e…`（92 条补丁，含 `nx769j-ownfs-hfs.patch`、`nx769j-gpu-addon-log.patch`）、
Data = `seed/hfs1g.dbr`（HFS+ 1 GiB，`data_ramdisk 5d34268c…`）、GPU addon 新版、
args = `native-ufs-root=1 launchd_unsecure_cache=1 sheng-aks=1 sheng-smp=1 armcpu-spi-ipi=1
allow-root-hash-mismatch=1 ssv-seal-broken=1 sheng-no-lc=1 nx769j_canvas=fill native-ownfs=hfs
nx769j-gpu=11 sheng-gpu-addon=1 -v debug=0x8 nx769j-console=1`。

### 上机判据

- 出现 `clients opened 1 closed 0` ⇒ 白名单修好，进入「桌面是否真的走 GPU」验证（流畅度、
  是否还有紫影/撕裂）。
- 仍为 0 ⇒ 查 `.clients` 是否真的铺到 `/private/var/ngpu/addons/NativeAdrenoMetal.clients`，
  以及 trust cache 里 `NativeAdrenoMetal` 的 CDHash 是否与签名一致。
- `clients opened` > 0 但依然卡 ⇒ 回到 GMU/HFI 启动序列（`GpuStockGmu.h`/`GpuHfiBootstrap.h`
  那套），即 `porting.toml:328-332` 记的 CCU-flush 遗留问题。
"""


def main() -> int:
    text = RECORD.read_text(encoding='utf-8')
    if '## 1.37 GPU addon 的客户端白名单' in text:
        print('section 1.37 already present')
        return 0
    RECORD.write_text(text.rstrip('\n') + '\n' + SECTION, encoding='utf-8')
    print(f'appended 1.37; record now {RECORD.stat().st_size} B')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
