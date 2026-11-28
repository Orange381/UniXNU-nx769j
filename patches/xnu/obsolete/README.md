# Obsolete patches (port/ipados-17.7.11)

These device patches were written against `xnu-8796.101.5` (iOS 16.5) and are no
longer needed on `xnu-10063.141.1` (iPadOS 17.7.11). They are kept for
reference, not applied.

| Patch | Why it is obsolete |
| --- | --- |
| `xnu-8796-arm64-kpc-backend.patch` | Creates `osfmk/arm64/kpc.c`. 10063 already ships that file and `files.arm64` already lists it (`osfmk/arm64/kpc.c optional config_cpu_counters`). |
| `linux-clang-kalloc-pointee-type.patch` | Adds `KALLOC_TYPE_IS_COMPATIBLE_PTR` and the pointee-type helpers to `osfmk/kern/kalloc.h`. 10063 has both natively, built on `__builtin_xnu_types_compatible` / `os_get_pointee_type`, which `scripts/linux/llvm-xnu-builtin-type.patch` provides in the toolchain clang. |
| `linux-clang-iorpc-kernel-content.patch` | Adds `kernelContent` to `struct IORPC`. 10063 already has it in both `iokit/IOKit/IORPC.h` (under `#ifdef KERNEL`) and the DriverKit copy; `iokit/DriverKit/IORPC.h` no longer exists as a separate file. |
| `linux-clang-uio-stackbuf-align.patch` | Adds `__attribute__((aligned(_Alignof(union iovecs))))` to every `uio_stackbuf_t uio_buf[...]` stack buffer. 10063 replaced all of them with the `UIO_STACKBUF(name, niov)` macro (`bsd/sys/uio_internal.h:207`), which declares a `uint64_t` array — already aligned, and no bare `uio_stackbuf_t uio_buf[` remains anywhere under `bsd/`. |
| `linux-clang-auto-var-init.patch` | Drops `-enable-trivial-auto-var-init-zero-knowing-it-will-be-removed-from-clang` from `makedefs/MakeInc.def`. 10063 already ships only `-ftrivial-auto-var-init=zero`; the old flag is gone, so the patch is a no-op that would apply as a reversal. |
