# Adreno 750 bring-up status (NX769J / SM8650)

Last updated: 2026-12-14 — project archived; this is the final snapshot.

Everything below was measured on hardware unless it says otherwise.

## Where the code lives

- `package/gpu/` — the mode gated bring-up ladder (`GpuPower.cpp`), the published
  accelerator (`GpuPublish.cpp`) and the kernel side helpers (`GpuKernelStubs.cpp`).
- `drivers/Adreno740/` — the UniXNU Adreno catalog: SMMU, GMU command DB, HFI,
  CP, zap, ring/submit/vm, and the `AGXDeviceUserClient` clients mount.
- `configs/nx769j_defconfig` — force-loads `libNX769JGpu.a`, built by
  `scripts/build-nx769j-gpu.py`. Regenerate the archive before linking a kernel:
  `unixnu build kernel` alone does not rebuild it.
- Userspace: `NativeAdrenoMetal.bundle` (Metal plugin + Turnip) is built on a
  macOS GitHub runner (`ci/gpu-userlands.yml`), packed into an `NGPUADD2`
  container by `scripts/make-nx769j-gpu-addon.py` and bind-mounted when
  `sheng-gpu-addon=1`.

## The ladder (`nx769j-gpu=<mode>`) — all of 1..11 pass on hardware

| mode | what it does | result |
| --- | --- | --- |
| 1 | read-only register snapshot | all 5 register windows map |
| 3 | CX GDSC + GCC AHB + SMMU vote clock | CX on; SMMU `id0 0x4c017e18 id1 0x40000016 id2 0x5511`, `gfsr 0` |
| 4 | GMU SMMU context, stream 5 | `step 7 status 0`, `sctlr 0x167`, `s2cr 1`, `cbar 0x1f300`, SMR `0x80000005` at all three sampling points |
| 6 | PLL0/PLL1, hub 200 MHz, GMU 260 MHz | `step 7 failed 0 lock-polls 2`, `pll1 e0000005/1`, `hub 505`, `gmu 303` |
| 7 | GMU cold start + HFI | `status 0 phase 7 hash 1 fw-init 100 hfi 1 ready`, `hfi protocol 8 acked c6 fw-error 0`, CM3 running |
| 8 | HFI perf vote + OOB `GPU_SET` | GX on (`gx-gdscr 80222000`), `RBBM_STATUS 0x00000001`, `GBIF_HALT 0` |
| 9 | `CP_INIT` + CP memory write | `polls 2`, fence passes, `HW_FAULT 0` |
| 10 | zap firmware | `init 0/0 mem-setup 0/0 (relocate 1) auth 0/0` |
| 11 | publish `NativeAdrenoGpu` + `AGXAccelerator` | `publish: … -> 0`, `accelerator registered, MetalPluginName NativeAdrenoMetal` |

Kernel side reaches a fully initialised Adreno 750: SMMU programmed, GMU
firmware booted and talking HFI, GX powered, CP executing commands, zap loaded.

## Clients mount: fixed

The earlier failure (`backboardd` refused four times, `slot 255`) is gone.
What changed: the sandbox grant patch now treats `NativeSandboxGrantProcess="*"`
as "grant everything" instead of matching a literal process name, the publish
run gained a kernel-side self-test (`native_adreno_client_selftest()`), and the
addon gained the built Turnip/Metal plugin. On hardware:

```
NX769J GPU selftest 1: createVm 0 space 1 vm 1
NX769J GPU selftest 1: open 0
NX769J GPU selftest 1: setScope base 4294967296 window 281470681743360 -> 0
NX769J GPU selftest 1: admitted, next_client 2
…
NX769J GPU clients: backboardd:o2 r0 c1 s0 p4096 e0
```

So the accelerator is published, `backboardd` opens it, takes slot 0, and the
kernel's own client path admits twice.

## Userland: Turnip enumerates the GPU

Running a user process on the ported kernel needed two kernel mechanisms:

- `nx769j-execswap=<path>=<replacement>` — swap a system binary on exec
  (used as `/usr/libexec/mobileactivationd=/private/var/ngpu/bin/vktest`).
- Sandbox and AMFI exec checks are ignored for anything under `/private/var/ngpu/bin/`.

With boot args `pandora_gpu_metal=1` and the plugin addon:

```
VKTEST: start (service IOAcceleratorES, Turnip's default)
VKTEST: device 'Turnip Adreno (TM) 750 (raytracing disabled)' vendor 0x5143 device 0x43051401 apt 1.4.354
VKTEST: part 1: vkEnumeratePhysicalDevices -> 0
VKTEST: part 1: vkCreateDevice -> 0
VKTEST: part 2: vkCreateBuffer / AllocateBufferMemory / vkMapMemory / vkCreateCommandPool / vkAllocateCommandBuffers / vkCreateFence -> 0
VKTEST: part 4: vkCreateComputePipelines (Turnip compiles the shader) -> 0
VKTEST: part 5: vkCreateGraphicsPipelines (Turnip compiles both shaders) -> 0
```

All Vulkan objects are created and Turnip compiles shaders.

## Where it stops: every `vkQueueSubmit` fails

```
NX769J SUBMIT: ring submit failed kr=0xe00002d6 a=1 b=0 pld=…
VKTEST: part 2: vkQueueSubmit -> -4 FAIL      (and parts 3, 4, 5)
```

`0xe00002d6` is `kIOReturnTimeout`; Turnip maps it to `VK_ERROR_DEVICE_LOST`.

Bisection that narrowed it down:

- The failing return is **not** `publishMapped`, `holdJob`, `vm->unusable()` or
  the submit path itself — with probes on all of them the log shows
  `NX769J SUBMIT: ring submit ok kr=0x0`. The submission is accepted.
- The failure is the wait: the fence value in memory is never written by the CP.
  `vkWaitForFences` returns 2 (VK_TIMEOUT) because Turnip polls that memory.
- **Plain** (non-framed) ring submissions issued by the kernel do complete and
  write their fence (`ring … done 3 last 4`).
- **Framed** submissions never complete — including one issued from the kernel
  itself (`NX769J GPU selftest: framed submit`, 8 CP_NOPs, 200 ms timeout):
  `sent 0 fence 4 seen 3 res 1`.
- The CP read pointer stays at **37** while the software write pointer grows
  (100 / 104 / 159 / 263 across builds): the CP does not appear to fetch the
  framed submissions at all, rather than stopping mid-stream.
- Boot-arg switches that remove parts of the framing do **not** help:
  `nx769j-ccu=0` (drop cache flush/invalidate), `nx769j-perf=0` (drop PERFCTR
  SRAM init + wait), `nx769j-gpu-table=0` (stay on the kernel page table),
  `nx769j-prologue=0xfff` (everything except the fence packet) and even
  `nx769j-prologue=0x1000` (fence packet only). All still `res 1`.

## Tools left in place for the next person

- `nx769j-prologue=<mask>` — bit mask over the framed prologue packets
  (bit0 ThreadControl, 1 WaitTimestamp, 2 ResetContextState, 3 lrz fence,
  4 SMMU table update, 5 PERFCTR SRAM, 6 invalidate fence, 7 CacheFlush7,
  8 CacheInvalidate7, 9 WaitForIdle, 10 timeline stamps, 11 SetMarker,
  12 the framed fence packet). Dropped packets drop their words too.
- `nx769j-ccu=0`, `nx769j-perf=0`, `nx769j-ring-wait=0`, `nx769j-gpu-table=0`.
- Heartbeat lines (coloured, every ~4 s): `ring0: r … w … done … last …`,
  `ring stall`, `ring geo`, `ring words`, `framed test`, `GPU clients`.
- WPTR instrumentation built but **never flashed**: heartbeat line
  `NX769J ring wptr: shadow … reg … flags … rptr … subs … tbl …` plus
  `nx769j-force-wptr=1` (writes `CP_RB_WPTR` unconditionally). Built as
  `boot.img` md5 `a2cecc59ca732d24fd8d2735e7b9067e` /
  `vendor_boot.img` md5 `2467ef61ef006e6a69aa8f3a0ec961c6`, kernel
  `055fc78612ee5895`, boot args include `nx769j-prologue=0x1000
  nx769j-force-wptr=1`.

The leading hypothesis at archive time: `submitFramed` does call `writeWptr`
(`current_` is true, one ring, no preemption), so the frozen read pointer is
either (a) the GMU AHB fence loop in `writeWptr` dropping the write — it gives
up after 200 drops and still returns success — or (b) the CP fetching but not
executing. The WPTR instrumentation distinguishes the two: `flags` bit4 = 1 and
`reg == shadow` means the write landed.

## Things still wrong, unrelated to the GPU stall

- `disk2`/`disk4` read retries: the root window reader returns EINVAL on a
  tail read past the end of the medium; mount probes trigger it. Counters were
  moved into the heartbeat (`NX769J disk hb: rejects …`); a real fix (clamp +
  host reset and retry instead of faking zero pages) is still open.
- `Too many corpses being created` from launchd while several daemons crash.
- UFS: a transfer error was once latched (host marked down) and the driver
  faked zero pages, which made APFS report a damaged medium.
- No battery/charger driver (no SPMI/PMIC in the DTS), no Wi-Fi, no cellular.
- Dynamic Island / 14 Pro status bar layout, Simplified Chinese default: not done.

## Prior known issues (from the early Turnip experiments, still relevant)

- `vktest` part 3/4 (image clear, compute dispatch) once ran correctly on an
  earlier image; part 5 (graphics draw) hung with `RBBM_STATUS 0x00800005`,
  CP stuck in the CCU flush. That hang did not reproduce after the GMU/HFI
  bring-up, because submissions now fail before reaching the CP.
- `vktest` part 2 (buffer fill/update readback) read back wrong data on the
  earlier image.

## Boot arguments used in the last experiments

```
native-ownfs=hfs sheng-data-persist=2 nx769j-gpu=11 sheng-gpu-addon=1
nx769j-execswap=/usr/libexec/mobileactivationd=/private/var/ngpu/bin/vktest
nx769j-exitlog=1 pandora_gpu_metal=1 -v debug=0x8 nx769j-console=1
```
