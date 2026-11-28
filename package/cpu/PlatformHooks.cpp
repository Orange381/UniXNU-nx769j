// SPDX-License-Identifier: BSD-2-Clause-Patent
// Definitions for two symbols the linked components reference but no component
// in this build provides once Sm8550Platform and the PMGR driver are out of it.
//
// Both are declared weak_import by their callers (ArmCpu.cpp:65,
// NativeRamBlock.cpp:27), but an address test such as
// `if (sleep == 1 && &arm64_platform_sleep_hook && ...)` is a strong reference
// for ld64, so the link needs a definition either way.

#include <pexpert/pexpert.h>
#include <vm/vm_kern.h>
#include <mach/boolean.h>

extern "C" {

// ArmCpu installs its own PSCI CPU_OFF handler here when platform-sleep=1. With
// the variable defined but unassigned, that boot argument switches sleep on and
// the default keeps it off, which is what a board without a PMGR driver wants.
// ld64 asserts when a common atom shares its address with the compiler's
// ltmp alias, so give the hook a real data section instead of __common.
__attribute__((section("__DATA,__data")))
void (*arm64_platform_sleep_hook)(boolean_t boot_cpu) = nullptr;

// NativeRamBlock calls this only under boot-payload-release=1, to hand the
// loader's copy of the packed seed back to the VM after hashing it. The kernel
// release lives in payload-addon-release.patch, which upstream carries for
// xnu-12377 (macOS 27) only: xnu-10063 changed the interface it patches.
// Returning false leaves those pages mapped, so the release simply does not
// happen and nothing is freed twice.
bool ml_static_mfree_prepare(vm_offset_t addr, vm_size_t bytes)
{
  (void)addr; (void)bytes;
  return false;
}

// The Adreno 750 archive (package/gpu, re-enabled once the vendor firmware is
// dumped) defines these strongly; until then bsd_init.c's nx769j-gpu=<mode>
// hooks resolve to no-ops so the CPU-rendered first boot links.
__attribute__((weak)) void nx769j_gpu_start(void) {}
__attribute__((weak)) void nx769j_gpu_report(void) {}

}
