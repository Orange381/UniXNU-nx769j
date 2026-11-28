/*
 * Link-time stand-ins for symbols the generic 27 kernel image expects but this
 * board's archives never provide. This file is compiled as C++ by the display
 * archive, so the definitions carry C linkage explicitly.
 */
#include <mach/kern_return.h>
#include <mach/kmod.h>
#include <sys/types.h>

#ifdef __cplusplus
extern "C" {
#endif

int houji_console_muted = 0;

kmod_info_t *
source_corecrypto14_original(void)
{
	return 0;
}

kern_return_t
source_corecrypto14_start_once(kmod_info_t *module, void *data)
{
	(void)module;
	(void)data;
	return KERN_FAILURE;
}

uint64_t
__llvm_profile_get_size_for_buffer_internal(const char *data_begin, const char *data_end,
    const char *counters_begin, const char *counters_end, const char *bitmap_begin,
    const char *bitmap_end, const char *names_begin, const char *names_end,
    const char *vtable_begin, const char *vtable_end, const char *vnames_begin,
    const char *vnames_end)
{
	(void)data_begin; (void)data_end; (void)counters_begin; (void)counters_end;
	(void)bitmap_begin; (void)bitmap_end; (void)names_begin; (void)names_end;
	(void)vtable_begin; (void)vtable_end; (void)vnames_begin; (void)vnames_end;
	return 0;
}

int
__llvm_profile_write_buffer_internal(char *buffer, const char *data_begin, const char *data_end,
    const char *counters_begin, const char *counters_end, const char *bitmap_begin,
    const char *bitmap_end, const char *names_begin, const char *names_end)
{
	(void)buffer; (void)data_begin; (void)data_end; (void)counters_begin; (void)counters_end;
	(void)bitmap_begin; (void)bitmap_end; (void)names_begin; (void)names_end;
	return -1;
}

#ifdef __cplusplus
}
#endif
