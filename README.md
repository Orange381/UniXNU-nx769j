# UniXNU-NX769J — iPadOS 27 on the RedMagic 9 Pro

UniXNU device repository for the **nubia RedMagic 9 series** — RedMagic 9 Pro,
9 Pro+, 9S Pro and 9S Pro+ — codename **NX769J**, Qualcomm **SM8650**
("pineapple", Snapdragon 8 Gen 3) with an **Adreno 750**.

UniXNU boots iOS/iPadOS on non-Apple ARM64 hardware through UEFI. This
repository carries everything that is specific to one board: the device tree,
the UEFI package, the board drivers (display, GPU, input, CPU, keystore), the
patch series, the build configuration and the porting record. Shared code lives
in [UniXNU](https://github.com/UniXNU/UniXNU) and in the component catalog.

**The repository targets iPadOS 27.0.1 (build 24A446).** The earlier iOS 16.5
work — which does boot to the SpringBoard desktop — is kept on the
[`ios16.5`](../../tree/ios16.5) branch and is not the state `main` describes.

## Where it stands

| | |
| --- | --- |
| OS target | iPadOS 27.0.1, build **24A446**, `arm64e`, userland Darwin 25.5.0 |
| Kernel | XNU **12377.121.6** (`ac9718fb…`) + the Darwin 26 syscall/KPI/shared-region patches |
| Firmware reference | iPad17,3 / `j820ap`, chip_id 33090, board_id 12 (used only for the kernelcache, device tree, trust cache and ROOT bundle list) |
| Identity forged by the ADT | **iPhone 18 Pro** (`iPhone19,2` / `V63AP`) |
| Panel | 1116x2480 at 480 dpi, DSI `bf068_rm692h0_6p8_magic9_dsc_cmd` |
| Storage | UFS 4.0, A/B, 4096-byte logical blocks, `super` 12 GiB, `userdata` LUN0 |
| Boot path | Mu-Silicium UEFI (`SILICIUM_UEFI.fd`, 3 MiB) → DarwinBoot → XNU |

| Milestone | 27 (this branch) | 16.5 (`ios16.5`) |
| --- | --- | --- |
| Kernel + payload + boot images build | yes, on the macOS CI runner | yes, locally |
| Reached the SpringBoard desktop | **not yet** | yes |
| Display | driver is the pre-`fill` revision: 1125x2436 canvas centred on a 1116x2480 panel | `fill` canvas 1179x2556 with the clip fix, full panel |
| GPU | Adreno 750 bring-up ladder M1–M11 passes; `clients opened` still 0 | same |
| Wi-Fi / Bluetooth / audio | not started | not started |
| Power key / battery | not started (needs SPMI + PM8550) | not started |

Nothing in this table is a claim about hardware that was not measured: every
register, partition and device-tree value traces back either to the retail
partition table of this handset, to the firmware volume dumped from it, or to
the Apple restore image it is derived from. Where a value is still unknown the
record says so and gives the command that would extract it.

## Identity: iPhone 18 Pro, not a guess

The ADT tells userland what device it is running on. `MobileGestalt` keys on a
20-byte `product-id`, not on the model string, so a fake model alone leaves
`MGGetProductType()` returning "unknown". Every value below was read out of
`Firmware/all_flash/DeviceTree.v63ap.im4p` inside
`iPhone19,2_27.0.1_24A446_Restore.ipsw` (range-read, 69 KB, no full download):

```toml
[adt.root.string]
model = "iPhone19,2"
target-type = "V63"
target-sub-type = "V63AP"
unique-model = "V63AP"
compatible = "V63AP"

[adt.product.string]
product-name = "iPhone 18 Pro"
product-description = "iPhone 18 Pro"
artwork-device-idiom = "phone"
artwork-display-gamut = "P3"
wifi-chipset = "proxima"
baseband-chipset = "int2"
graphics-featureset-class = "APPLE11"
graphics-featureset-fallbacks = "APPLE10:APPLE9:APPLE8:…:GLES2,0"

[adt.product.u32]
artwork-device-subtype = 2622      # 874 pt x 3
artwork-scale-factor = 3

[adt.product.bytes]
product-id = "158a9eaeae30e6816d0dcb6ff23092ebb433586d"
```

The logical canvas for this identity is **1206x2622** (402x874 pt at 3x); the
27 display driver still needs that canvas ported from the 16.5 branch.

## Building

Two halves, because two steps genuinely need macOS:

**1. Kernel, payload and the disk images** (Linux, WSL is fine — this is how
`main` was produced):

```sh
cd UniXNU
export CCACHE="python3 ../UniXNU-NX769J/scripts/compile-records.py"   # no CCACHE, no bootstrap
unset UNIXNU_XNU_ARCH UNIXNU_IOS_VERSION                              # exporting these breaks the kernel build
./unixnu fetch   -D ../UniXNU-NX769J
./unixnu defconfig nx769j_defconfig -D ../UniXNU-NX769J
./unixnu build kernel  -D ../UniXNU-NX769J -j 8 --ipsw /root/ipsw/24A446.ipsw
./unixnu build payload -D ../UniXNU-NX769J --uefi /root/unixnu/uefi-sheng --unique-chip-id 0xE90FC445
```

Archives live in `CONFIG_XNU_EXTRA_LD_ARCHIVES`, so after changing anything
under `package/` you must delete
`out/nx769j/<profile>/nx769j/tree/build/xnu/ios-obj/DEVELOPMENT_ARM64_BCM2837/mach.development.bcm2837.unstripped`
or the linker silently keeps the old kernel.

**2. The parts macOS has to do** — AEA decryption of the OS/SystemOS volumes,
VerifiedRoot policy signing, the Data seed, the Metal userland — run in GitHub
Actions on `macos-26`:

- `nx769j-27-build.yml` — IPSW → `decrypt_aea` → per-volume policy → Data seed
  → kernel → payload → `boot.img` / `vendor_boot.img`. Inputs: a stock
  `vendor_boot.img` and `SILICIUM_UEFI.fd` (both attached to the `ci-inputs`
  release).
- `data-seed.yml` — builds the APFS Data seed and pins its volume UUID.
- `gpu-userlands.yml` — Turnip + Metal bridge + `NativeAdrenoMetal.bundle`.

## Flashing (9008 / Firehose)

`fastboot flash` is a dead end on this handset: `getvar` answers, but `flash`,
`boot` and `set-active` all return `remote: 'unknown command'`. Everything goes
through the Snapdragon 9008 mode:

```sh
QSaharaServer.exe -p \.\COM7 -s 13:prog_ufs_firehose_sm8650_ddr.elf
fh_loader.exe --port=\.\COM7 --memoryname=ufs --noprompt               --sendxml=write_boot_b.xml --search_path=out
fh_loader.exe --port=\.\COM7 --memoryname=ufs --noprompt --power=reset,1
```

| Partition | LUN | start sector | sectors | size |
| --- | --- | --- | --- | --- |
| `boot_b` | 4 | 462810 | 19672 | 96 MiB |
| `vendor_boot_b` | 4 | 632474 | 24576 | 96 MiB |
| `vbmeta_b` | 4 | 487438 | 16 | 64 KiB |

`SECTOR_SIZE_IN_BYTES=4096`; the sector count is the file size divided by 4096.
Reading a partition back needs a `<read>` element, not `<program>
--convertprogram2read`. After `--power=reset,1` the target is back in Sahara, so
re-run `QSaharaServer` before the next `fh_loader` call.

## Branches

| Branch | What it is |
| --- | --- |
| `main` | iPadOS 27.0.1 port (this file) |
| `ios16.5` | iOS 16.5 / 20F66 port that boots to the desktop; GPU publishes but no client attaches |
| `port/ipados-17.7.11` | iOS 17.7.11 attempt, blocked by the prelink segment gap |

## Known issues

- **27 has not been booted yet.** The build pipeline is the open item; the first
  image is being produced by `nx769j-27-build.yml`.
- The 27 display driver predates the `fill` canvas and the clip fix, so it will
  letterbox and show uninitialised rows at the top of the panel.
- `nx769j_canvas=fill` and the GPU addon packing are 16.5-era; they are not in
  this tree yet.
- GPU: the Adreno 750 GMU cold start, HFI handshake, CP init and zap load all
  pass on 16.5, but `clients opened` stays 0 — the Metal plugin is never
  attached by a client process.
- `userdata` still holds Android; a 32 GiB HFSX root like the houji port would
  replace it, and that decision is not made here.

## Documentation

- [`porting/records/nx769j.md`](porting/records/nx769j.md) — the full porting
  record: every milestone, every panic, every dead end, with the numbers.
- [`docs/porting-notes.md`](docs/porting-notes.md) — the narrative version.
- [`docs/troubleshooting.md`](docs/troubleshooting.md) — symptom → cause → fix.
- [`device-inputs.md`](device-inputs.md) — hardware values read from this unit.

## Licence

Board code follows the UniXNU device-repository convention. Components keep
their own licences; see the component catalog for each.
