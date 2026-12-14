// SPDX-License-Identifier: BSD-2-Clause-Patent
// NX769J Adreno 750 user-space surface (nx769j-gpu=11), after GpuCommand.cpp left the CP running on ring 0:
//
//   1. UniXNU NativeAdrenoPublish: a NativeAdrenoGpuPublished service whose connections (AGXDeviceUserClient) each get a
//      NativeAdrenoUserClient core with its own GPU address space on the one ring; it carries NativeAdrenoABI.h version 2,
//      the ABI Turnip's Darwin backend and the Metal plugin are built against (scripts/build-nx769j-metal.sh).
//   2. The accelerator iOS 16's Metal discovery looks for: IOServiceMatching("IOAcceleratorES"), then MetalPluginName ->
//      /System/Library/Extensions/<name>.bundle and MetalPluginClassName. Apple's IOGPUFamily (which owns IOAcceleratorES)
//      is not in this kernelcache, so the class is defined here, empty, as ios-fuxi and data-a-live do on iOS 16. The
//      subclass is named AGXAccelerator, the class name Apple's sandbox profiles accept, as UniXNU's and data-a-live's are.
//      Its opens (type 0x4147, Turnip's default) are NativeAdrenoPublish's connections.
//
// Device facts for Turnip (NativeAdrenoAbiDeviceInfo): chip 0x43051401, GMEM 3 MiB at 16 MiB, UCHE trap base, UBWC 4.0 with
// highest bank bit 16, swizzle levels 2 and 3, eight-channel macrotiles (a6xx_calc_ubwc_config, a740 family, Linux v6.16).
#include <IOKit/IOLib.h>
#include <IOKit/IOService.h>
#include <IOKit/IOUserClient.h>
#include <IOKit/IOPlatformExpert.h>
#include <pexpert/pexpert.h>
#include <stdarg.h>

#include "NativeAdrenoABI.h"
#include "NativeAdrenoGpuContext.h"
#include "NativeAdrenoRing.h"
#include "NativeAdrenoSubmit.h"
#include "NativeAdrenoTimer.h"
#include "NativeAdrenoVm.h"
#include "GpuBridge.h"

extern "C" IOReturn native_adreno_publish(NativeAdrenoVm *vm, NativeAdrenoSubmit *submit, NativeAdrenoRing *ring,
    const NativeAdrenoRingClock *clock, const NativeAdrenoTimer *timer, const NativeAdrenoAbiDeviceInfo *info,
    uint32_t input_bits, uint32_t output_bits);
extern "C" IOReturn native_adreno_new_user_client(IOService *, task_t, void *, UInt32, OSDictionary *, IOUserClient **,
    unsigned);
extern "C" uint32_t native_adreno_publish_stats(uint32_t *closed);
extern "C" void native_adreno_mount_fail_stats(uint32_t *out, uint32_t *logcount);
extern "C" void native_adreno_sel_stats(uint32_t *out, uint32_t *last);
extern volatile unsigned long long native_data_io_reads;
extern volatile unsigned long long native_data_io_writes;

// Apple's base of every GPU accelerator, as iOS 16's Metal discovery matches it. Empty: Metal only reads its properties
// and opens it; the opens are served by the subclass.
class IOAcceleratorES : public IOService {
	OSDeclareDefaultStructors(IOAcceleratorES);
};
OSDefineMetaClassAndStructors(IOAcceleratorES, IOService);

class AGXAccelerator : public IOAcceleratorES {
	OSDeclareDefaultStructors(AGXAccelerator);
public:
	IOReturn newUserClient(task_t owningTask, void *securityID, UInt32 type, OSDictionary *properties,
	    IOUserClient **handler) APPLE_KEXT_OVERRIDE;
	OSObject *copyProperty(const char *key) const APPLE_KEXT_OVERRIDE;
};
OSDefineMetaClassAndStructors(AGXAccelerator, IOAcceleratorES);

IOReturn
AGXAccelerator::newUserClient(task_t owningTask, void *securityID, UInt32 type, OSDictionary *properties,
    IOUserClient **handler)
{
	/* Probe retired: backboardd reopens this often enough to bury everything else. */
	return native_adreno_new_user_client(this, owningTask, securityID, type, properties, handler, 0);
}

OSObject *
AGXAccelerator::copyProperty(const char *key) const
{
	printf("\033[32mNX769J GPU prop: asks %s\033[0m\n", key ? key : "(null)");
	return IOService::copyProperty(key);
}

extern "C" void native_adreno_conn_stats(uint32_t *out);
extern "C" bool native_adreno_submit_rings(uint32_t *out);
extern "C" void native_adreno_ring_words(uint32_t, uint32_t, uint32_t *, uint32_t);
extern "C" void native_adreno_ring_geometry(uint32_t, uint64_t *);
extern "C" void native_adreno_ring_cp(uint32_t, uint32_t *);
extern "C" void native_adreno_ring_fence(uint32_t, uint32_t *, uint32_t);
extern "C" bool native_adreno_ring_stall(uint32_t index,uint32_t *out);
extern "C" void native_adreno_ring_wptr(uint32_t, uint32_t *);
extern "C" unsigned nx_disk_reject_count;
extern "C" { extern volatile uint32_t native_adreno_framed_test[6]; }
extern "C" unsigned nx_disk_clamp_count;
extern "C" { extern volatile unsigned native_adreno_client_submit_ok, native_adreno_client_submit_fail, native_adreno_client_submit_last, native_adreno_client_submit_fence; }
extern "C" { extern volatile uint32_t native_adreno_vm_fail[4]; }
extern "C" { extern volatile uint32_t native_adreno_recover_trace[4]; }
extern "C" { extern volatile uint32_t native_adreno_client_submit_pid; }
extern "C" { extern volatile uint32_t native_adreno_poison_site, native_adreno_poison_count; }
extern "C" { extern volatile uint32_t native_adreno_ring_poison_site, native_adreno_ring_poison_count; }
extern "C" { extern volatile const char *native_adreno_poison_where, *native_adreno_ring_poison_where; }
extern "C" { extern volatile uint32_t native_adreno_ring_pack[2]; }
extern "C" unsigned native_ufs_window_stage[6];
extern "C" unsigned nx_disk_reject_last[8];

namespace nx769j_gpu {
namespace {
void say(const char *fmt, ...) __attribute__((format(printf, 1, 2)));
void say(const char *fmt, ...)
{
	char text[168];
	va_list ap;
	va_start(ap, fmt);
	vsnprintf(text, sizeof(text), fmt, ap);
	va_end(ap);
	report(text);
}

NativeAdrenoSubmit gSubmit;
NativeAdrenoTimer gTimer;
NativeAdrenoRingClock gClock;
NativeAdrenoAbiDeviceInfo gInfo = {0x43051401u, 3u << 20, 0x1000000ull, 0x1fffffffff000ull, GpuClientVaStart, 0, 16, 6, 1, 4,
                                   NativeAdrenoDeviceClientIova, 0};

int timerRead(void *, uint32_t reg, uint32_t *value) { return gpuRead32(nullptr, reg, value); }
const NativeAdrenoTimeIo gTimerIo{nullptr, timerRead};
} // namespace

extern "C" { extern volatile int native_gpu_addon_stage, native_gpu_addon_status, native_gpu_addon2_stage, native_gpu_addon2_status, native_gpu_addon3_stage, native_gpu_addon3_status, native_gpu_addon5_stage, native_gpu_addon5_status; }
extern "C" int native_adreno_client_selftest(void);

bool
publish()
{
	progress(0xc0);
	NativeAdrenoVm *vm = NativeAdrenoGpuContextVm();
	NativeAdrenoRing *ring = commandRing();
	if (!vm || !ring) {
		say("publish: no GPU VM or ring");
		return false;
	}
	const IOReturn attached = gSubmit.attach(vm, ring);
	const IOReturn timer = gTimer.attach(&gTimerIo, NativeAdrenoTimeCp);
	const unsigned ias = NativeAdrenoGpuContextInputBits();
	gInfo.va_size = ias > 32 ? (1ull << ias) - GpuClientVaStart : 0;
	gClock = commandClock();
	progress(0xc1);
	const IOReturn published = attached ? attached :
	    native_adreno_publish(vm, &gSubmit, ring, &gClock, timer ? nullptr : &gTimer, &gInfo, ias, 40);
	say("publish: submit %x timer %x ias %u va %llx -> %x", unsigned(attached), unsigned(timer), ias,
	    (unsigned long long)gInfo.va_size, unsigned(published));
	if (published) {
		return false;
	}
	progress(0xc2);
	AGXAccelerator *accelerator = new AGXAccelerator;
	if (!accelerator || !accelerator->init()) {
		say("accelerator: allocation failed");
		return false;
	}
	// The keys Metal's _MTLRegisterDevices reads; the bundle reaches /System/Library/Extensions through the GPU addon
	// mount. NativeSandboxGrantProcess (zzw-native-adreno-sandbox-grant) lets every Metal client open it.
	accelerator->setProperty("MetalPluginName", "NativeAdrenoMetal");
	accelerator->setProperty("MetalPluginClassName", "NativeAdrenoMetalDevice");
	accelerator->setProperty("NativeSandboxGrantProcess", "*");
	if (!accelerator->attach(IOService::getPlatform())) {
		accelerator->release();
		say("accelerator: attach failed");
		return false;
	}
	accelerator->registerService();
	say("accelerator: IOAcceleratorES/AGXAccelerator registered, MetalPluginName NativeAdrenoMetal");
	// No userland is needed to prove the client path: this runs mount()'s steps in the kernel and reports which one refuses.
	if (native_adreno_client_selftest()) { say("\033[32mselftest: client path admitted twice\033[0m"); }
	return true;
}

extern "C" { extern volatile uint32_t native_adreno_bo_memory[8], native_adreno_table_switches[8],
    native_adreno_view_diag[6], native_adreno_view_kept; }
extern "C" volatile uint32_t native_ufs_host_state[8];
extern "C" { extern volatile uint32_t nx769j_island_injected, nx769j_island_open_refused,
    nx769j_island_map_refused, nx769j_corpse_count, nx769j_corpse_last[2];
    extern volatile int nx769j_plist_status; }
extern "C" void native_adreno_client_summary(char *out, size_t cap);

void
publishReport()
{
	uint32_t closed = 0;
	const uint32_t opened = native_adreno_publish_stats(&closed);
	uint32_t mf[4] = {0, 0, 0, 0};
	uint32_t logcount = 0;
	native_adreno_mount_fail_stats(mf, &logcount);
	char text[128];
	snprintf(text, sizeof(text), "clients opened=%u closed=%u | fail %u/%u %u n%u | log %u",
	    opened, closed, mf[0], mf[1], mf[2], mf[3], logcount);
	printf("\033[36mNX769J GPU %s\033[0m\n", text);
	printf("\033[36mNX769J GPU addon hb: ext %d/%d daemons %d/%d wallpaper %d/%d agents %d/%d\033[0m\n",
	    native_gpu_addon_stage, native_gpu_addon_status, native_gpu_addon2_stage, native_gpu_addon2_status,
	    native_gpu_addon3_stage, native_gpu_addon3_status, native_gpu_addon5_stage, native_gpu_addon5_status);
	{uint32_t rr[8]={0};
	 const bool nx_rings=native_adreno_submit_rings(rr);
	 if(nx_rings) {
	  printf("\033[36mNX769J ring0: r %u w %u done %u last %u | ring1: r %u w %u done %u last %u\033[0m\n",
	   rr[0],rr[1],rr[2],rr[3],rr[4],rr[5],rr[6],rr[7]);
	  {uint32_t wp[6]={0};
	   native_adreno_ring_wptr(0,wp);
	   printf("\033[36mNX769J ring wptr: shadow %u reg %u flags %04x rptr %u subs %u tbl %08x\033[0m\n",
	    wp[0],wp[1],wp[2],wp[3],wp[4],wp[5]);}
		 if(native_adreno_framed_test[0]==0x46524d44u)
		  printf("\033[96mNX769J framed test: sent %u fence %u seen %u res %u ptr %u\033[0m\n",(unsigned)native_adreno_framed_test[1],(unsigned)native_adreno_framed_test[2],(unsigned)native_adreno_framed_test[3],(unsigned)native_adreno_framed_test[4],(unsigned)native_adreno_framed_test[5]);
	 } else {
	  printf("\033[36mNX769J ring0: unavailable\033[0m\n");
	 }
	 if(nx_rings) {
	  uint32_t rw[16]={0};
	  const uint32_t at=rr[0]>8?rr[0]-8:0;
	  native_adreno_ring_words(0,at,rw,16);
	  printf("\033[33mNX769J ring words @%u: %08x %08x %08x %08x %08x %08x %08x %08x | %08x %08x %08x %08x %08x %08x %08x %08x\033[0m\n",
	   at,rw[0],rw[1],rw[2],rw[3],rw[4],rw[5],rw[6],rw[7],rw[8],rw[9],rw[10],rw[11],rw[12],rw[13],rw[14],rw[15]);
	  uint32_t st[24]={};
	  const bool nx_ok=native_adreno_ring_stall(0,st);
	  printf("\033[33mNX769J ring stall: ok %d rbbm %08x int %08x hwf %x st1 %08x prot %08x ib1 %08x%08x rem1 %u rem2 %u cp-rptr %u cp-wptr %u\033[0m\n",
	   (int)nx_ok,st[0],st[4],st[5],st[6],st[7],st[11],st[10],st[12],st[15],st[8],st[9]);
	  {uint64_t geo[4]={0,0,0,0};
	   uint32_t cp[3]={0,0,0};
	   native_adreno_ring_geometry(0,geo);
	   native_adreno_ring_cp(0,cp);
	   printf("\033[33mNX769J ring geo: ring %llx/%llu fence %llx/%llu | cp-int %05x sqe-op %08x hw-fault %08x\033[0m\n",
	    (unsigned long long)geo[0],(unsigned long long)geo[2],(unsigned long long)geo[1],(unsigned long long)geo[3],
	    cp[0],cp[1],cp[2]);
	   {uint32_t fw[8]={}; native_adreno_ring_fence(0,fw,8);
	    printf("\033[33mNX769J fence words: %08x %08x %08x %08x %08x %08x %08x %08x\033[0m\n",
	     fw[0],fw[1],fw[2],fw[3],fw[4],fw[5],fw[6],fw[7]);}}
	 }
	}
	{
	  static unsigned nx_disk_seen=0xffffffffu; static int nx_disk_warm=0;
	  const unsigned nx_rej=nx_disk_reject_count, nx_clamp=nx_disk_clamp_count;
	  if(nx_rej!=nx_disk_seen||nx_disk_warm<4){
	   nx_disk_warm+=1; nx_disk_seen=nx_rej;
	   const unsigned *d=nx_disk_reject_last;
	   const char *k=d[0]==0?"data":d[0]==1?"root-w":"root-r";
	   printf("\033[%smNX769J disk hb: rejects %u clamp %u last %s block %u%08x count %u limit %u len %u dir %d | win %u/%u/%u/%u\033[0m\n",
	    nx_rej?"31":"32",nx_rej,nx_clamp,k,d[6],d[1],d[2],d[3],d[4],(int)d[5],
	    native_ufs_window_stage[1],native_ufs_window_stage[2],native_ufs_window_stage[3],native_ufs_window_stage[4]);} }
	{ /* What the render server's own submissions did: the count that landed, the count that
	   * did not, and the last status word. Red the moment anything is refused. */
	  const unsigned nx_ok=native_adreno_client_submit_ok,nx_bad=native_adreno_client_submit_fail;
	  uint32_t rr[8]={0}; native_adreno_submit_rings(rr);
	  printf("\033[%smNX769J gpu job hb: submit ok %u fail %u last %08x fence %u | ring done %u last %u | by %u\033[0m\n",
	   nx_bad?"31":"32",nx_ok,nx_bad,native_adreno_client_submit_last,native_adreno_client_submit_fence,rr[2],rr[3],native_adreno_client_submit_pid);
	  if (nx_bad) printf("\033[31mNX769J gpu vm hb: fails %u last %08x line %u detach %u | rec %u/%u/%u/%u\033[0m\n",
	   native_adreno_vm_fail[0],native_adreno_vm_fail[1],native_adreno_vm_fail[2],native_adreno_vm_fail[3],
	   native_adreno_recover_trace[0],native_adreno_recover_trace[1],native_adreno_recover_trace[2],native_adreno_recover_trace[3]);
	  if (nx_bad) {
	   printf("\033[31mNX769J gpu poison hb: submit site %u count %u at %s\033[0m\n",native_adreno_poison_site,native_adreno_poison_count,native_adreno_poison_where?(const char *)native_adreno_poison_where:"-");
	   printf("\033[31mNX769J gpu poison hb: ring site %u count %u at %s\033[0m\n",native_adreno_ring_poison_site,native_adreno_ring_poison_count,native_adreno_ring_poison_where?(const char *)native_adreno_ring_poison_where:"-");}
	  printf("\033[36mNX769J ring pack: reserved %u packed %u\033[0m\n",native_adreno_ring_pack[0],native_adreno_ring_pack[1]);}
	{ /* Everything a bring-up question may ask for, once every fourth beat: register
	   * state the ring cannot show, the sandbox/island counters and the heap sides. */
	  static unsigned nx_diag_tick;
	  if ((nx_diag_tick++ & 3u) == 0) {
	   uint32_t ds[24] = {0};
	   const bool nx_st = native_adreno_ring_stall(0, ds);
	   printf("\033[90mNX769J diag stall: ok %d %08x %08x %08x %08x %08x %08x %08x %08x"
	       " | %08x %08x %08x %08x %08x %08x %08x %08x | %08x %08x %08x %08x %08x %08x\033[0m\n",
	       (int)nx_st, ds[0], ds[1], ds[2], ds[3], ds[4], ds[5], ds[6], ds[7],
	       ds[8], ds[9], ds[10], ds[11], ds[12], ds[13], ds[14], ds[15],
	       ds[16], ds[17], ds[18], ds[19], ds[20], ds[21]);
	   printf("\033[90mNX769J diag island: injected %u open-refused %u map-refused %u"
	       " | disabled.plist %d\033[0m\n",
	       nx769j_island_injected, nx769j_island_open_refused, nx769j_island_map_refused,
	       nx769j_plist_status);
	   printf("\033[90mNX769J diag corpse: %u last pid %d name %.4s\033[0m\n",
	       nx769j_corpse_count, (int)nx769j_corpse_last[0],
	       (const char *)&nx769j_corpse_last[1]);
	   printf("\033[90mNX769J diag ufs: ready %u poisoned %u down %u last %08x ocs %02x lba %u%08u\033[0m\n",
	       native_ufs_host_state[0], native_ufs_host_state[1], native_ufs_host_state[2],
	       native_ufs_host_state[3], native_ufs_host_state[4], native_ufs_host_state[5],
	       native_ufs_host_state[6]);
	   printf("\033[90mNX769J diag bo: mem %u/%u/%u/%u | tables %u/%u/%u/%u"
	       " | view %u kept %u\033[0m\n",
	       native_adreno_bo_memory[0], native_adreno_bo_memory[1],
	       native_adreno_bo_memory[2], native_adreno_bo_memory[3],
	       native_adreno_table_switches[0], native_adreno_table_switches[1],
	       native_adreno_table_switches[2], native_adreno_table_switches[3],
	       native_adreno_view_diag[0], native_adreno_view_kept);
	  }}
	{ char nx_cs[400]; native_adreno_client_summary(nx_cs, sizeof nx_cs);
	  if (nx_cs[0]) printf("\033[33mNX769J GPU gpu clients:%s\033[0m\n", nx_cs); }
}
} // namespace nx769j_gpu
