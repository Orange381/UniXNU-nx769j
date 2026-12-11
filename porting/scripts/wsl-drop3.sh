#!/usr/bin/env bash
set -u
D=/root/unixnu/UniXNU-NX769J
cd "$D" || exit 1
echo "== 工具链 clang 的 builtin 测试 =="
/opt/unixnu-linux/llvm/bin/clang --target=x86_64-linux-gnu -c -o /tmp/b.o /tmp/b.c && echo "  builtin 可用（编译通过）"

echo
echo "== 把 3 个补丁移到 obsolete/ =="
mkdir -p patches/xnu/obsolete
for f in xnu-8796-arm64-kpc-backend.patch linux-clang-kalloc-pointee-type.patch linux-clang-iorpc-kernel-content.patch; do
  git mv "patches/xnu/$f" "patches/xnu/obsolete/$f" && echo "  moved $f"
  sed -i "\|^$f\$|d" patches/xnu/series
done
cat > patches/xnu/obsolete/README.md <<'EOF'
# Obsolete patches (port/ipados-17.7.11)

These device patches were written against `xnu-8796.101.5` (iOS 16.5) and are no
longer needed on `xnu-10063.141.1` (iPadOS 17.7.11). They are kept for
reference, not applied.

| Patch | Why it is obsolete |
| --- | --- |
| `xnu-8796-arm64-kpc-backend.patch` | Creates `osfmk/arm64/kpc.c`. 10063 already ships that file and `files.arm64` already lists it (`osfmk/arm64/kpc.c optional config_cpu_counters`). |
| `linux-clang-kalloc-pointee-type.patch` | Adds `KALLOC_TYPE_IS_COMPATIBLE_PTR` and the pointee-type helpers to `osfmk/kern/kalloc.h`. 10063 has both natively, built on `__builtin_xnu_types_compatible` / `os_get_pointee_type`, which `scripts/linux/llvm-xnu-builtin-type.patch` provides in the toolchain clang. |
| `linux-clang-iorpc-kernel-content.patch` | Adds `kernelContent` to `struct IORPC`. 10063 already has it in both `iokit/IOKit/IORPC.h` (under `#ifdef KERNEL`) and the DriverKit copy; `iokit/DriverKit/IORPC.h` no longer exists as a separate file. |
EOF
echo
echo "== series 现有行数 =="
wc -l patches/xnu/series
echo
echo "== git diff --stat =="
git --no-pager diff --stat
git --no-pager diff --cached --stat