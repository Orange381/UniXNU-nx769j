# Adreno 750 bring-up status (NX769J / SM8650)

Last updated: 2026-12-11

This file tracks the native GPU work on the RedMagic 9 Pro port. Everything below
was measured on hardware, not inferred from the Linux driver.

## Where the code lives

- `package/gpu/` — mode gated bring-up ladder (`GpuPower.cpp`), the published
  accelerator (`GpuPublish.cpp`) and kernel side stubs (`GpuKernelStubs.cpp`).
- `drivers/Adreno740/` — the UniXNU Adreno catalog: SMMU, GMU command DB, HFI,
  CP, zap, and the `AGXDeviceUserClient` that clients mount.
- `configs/nx769j_defconfig` — `CONFIG_XNU_EXTRA_LD_ARCHIVES` force-loads
  `libNX769JGpu.a`, built by `scripts/build-nx769j-gpu.py` from
  `.cache/gpu-firmware/` (4 firmware blobs) and `.cache/adreno-source/` (Linux
  v6.16 sources). The archive is not produced by `unixnu build kernel`; it has
  to be regenerated explicitly before linking.
- Userspace: `NativeAdrenoMetal.bundle` (plugin + Turnip) is packed into a
  `NGPUADD2` container, injected into the payload and bind-mounted over
  `/System/Library/Extensions` when `sheng-gpu-addon=1`.

## The ladder (`nx769j-gpu=<mode>`)

| mode | what it does | result |
| --- | --- | --- |
| 1 | read-only register snapshot | all 5 register windows map; CX domain off as expected |
| 3 | CX GDSC + GCC AHB + SMMU vote clock | CX on; SMMU `id0 0x4c017e18 id1 0x40000016 id2 0x5511`, `gfsr 0` |
| 4 | GMU SMMU context, stream 5 | `step 7 status 0`, `sctlr 0x167`, `s2cr 1`, `cbar 0x1f300`, SMR `0x80000005` at all three sampling points |
| 6 | PLL0/PLL1, hub 200 MHz, GMU 260 MHz | `step 7 failed 0 lock-polls 2`, `pll1 e0000005/1`, `hub 505`, `gmu 303` |
| 7 | GMU cold start + HFI | `status 0 phase 7 hash 1 fw-init 100 hfi 1 ready`, `hfi protocol 8 acked c6 fw-error 0`, CM3 running |
| 8 | HFI perf vote + OOB `GPU_SET` | GX domain on (`gx-gdscr 80222000`), `RBBM_STATUS 0x00000001`, `GBIF_HALT 0` |
| 9 | `CP_INIT` + CP memory write | `polls 2`, `rptr/wptr 11/11`, fence passes, `HW_FAULT 0` |
| 10 | zap firmware | `init 0/0 mem-setup 0/0 (relocate 1) auth 0/0` |
| 11 | publish `NativeAdrenoGpu` + `AGXAccelerator` | `publish: … -> 0`, `accelerator registered, MetalPluginName NativeAdrenoMetal` |

So the kernel side reaches a fully initialised Adreno 750: SMMU programmed, GMU
firmware booted and talking HFI, GX powered, CP executing commands, zap loaded.
The old note that CP hangs in a CCU flush (`RBBM_STATUS 0x00800005`) does **not**
reproduce once the GMU/HFI bring-up runs first.

## Where it stops: clients cannot mount

`NX769J GPU clients: backboard:o4 r4 c4 s255 p8 e0` — `backboardd` asks four
times, is refused four times, never receives a slot (`slot 255`), and the only
thing it got as far as mapping was 8 MiB.

The refusal is here (`drivers/Adreno740/NativeAdrenoPublish.cpp`, around line 1226):

```c
    IOReturn refusal=kIOReturnSuccess;
    if(capped)refusal=kIOReturnBusy;
    else if(!connection->mount(kernel))refusal=kIOReturnBusy;   /* no address space or queue range */
```

Address space is not the problem: publish reports `ias 48 va fff7f0000000`, and
`clientWindowBytes(48) = 2^48 - 0xfff7f0000000 ≈ 32 GiB`. That leaves `capped`
or the queue range handed to `connection->mount()`. The `capped`/`mounted`
counters were added to the heartbeat (`NX769J GPU conn hb: capped … mounted …
bits … window …`) but the build that carries them has not produced a reading
yet, because the first attempt inserted the `printf` inside the argument list of
the neighbouring `snprintf` and the line never executed.

Things that were tried and are ruled out:

- **Client allowlist.** `scripts/make-nx769j-gpu-addon.py` used to filter the
  `.clients` list down to packaged executables, and `build-images.sh` passed
  `--clients vktest`, so only `vktest` was ever allowed to ask. Fixed: explicit
  list, plus the `NativeAdrenoMetal.publish` marker file.
- **Wildcard clients.** `*` makes clients connect (5 opened) but the UI processes
  then die and the desktop never comes up. Not a usable configuration.
- **Userspace plugin presence.** The addon installs 6 files into
  `/private/var/ngpu` (`files 6/6`), the Extensions union mount succeeds and the
  plugin `Info.plist` is visible through it (`addon probe 0`).

## Path not taken (for the record)

The meizu21 port (`Yish1/UniXNU-meizu21`) does not use the in-kernel
accelerator at all: its `NativeAdrenoMetalPlugin.mm` builds the GPU inside the
client process with Turnip + metal2vulkan, and `NativeAdrenoMetal.publish` is
just a switch. Copying that means replacing our whole userspace GPU stack, which
is a different project. Worth keeping as fallback if `connection->mount()` turns
out to be structural.

## Build recipe

```sh
cd out/nx769j/ios-16.5-20F66/nx769j/tree
UNIXNU_DEVICE=/root/unixnu/UniXNU-NX769J UNIXNU_XNU_ARCH=arm64 \
UNIXNU_IOS_VERSION=16.5 python3 scripts/build-nx769j-gpu.py

cd /root/unixnu/UniXNU
unset UNIXNU_XNU_ARCH UNIXNU_IOS_VERSION   # otherwise kernel_target rejects the objects
rm -f out/nx769j/ios-16.5-20F66/nx769j/tree/build/xnu/ios-obj/DEVELOPMENT_ARM64_BCM2837/mach.development.bcm2837.unstripped
./unixnu build kernel -D ../UniXNU-NX769J -j 8 --ipsw /root/ipsw/20F66.ipsw

NX_DATA=/path/to/data.dbr NX_GPU_ARTIFACT=/path/to/nx769j-gpu-user.zip \
NX_EXTRA_ARGS='native-ownfs=hfs sheng-data-persist=2 nx769j-gpu=11 sheng-gpu-addon=1 -v debug=0x8' \
bash porting/scripts/build-images.sh --skip-kernel
```

Deleting the `.unstripped` file matters: `ld` only relinks when the XNU objects
change, so edits inside `libNX769JGpu.a` are otherwise silently ignored.

## Unrelated blocker on the same builds

The boot currently floods the console with CommCenter / gpsd / watchdog /
mobileactivation corpse messages (`Too many corpses being created`). That is a
userspace launchd problem and independent of the GPU: nothing in the GPU path
panics or faults. Attempts to quiet it by shipping per-job plists with
`Disabled` in the addon had no effect, because iOS launchd only honours
`/private/var/db/com.apple.xpc.launchd/disabled.plist`; the kernel side attempts
to write that file did not survive patch replay and were reverted.
