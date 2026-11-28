/*
 * Link-time stand-ins for symbols the generic 27 kernel image expects but this
 * board's archives never provide. Everything here is inert: the corecrypto
 * source-provider hooks report "none", the PGO dump refuses, and the console
 * mute flag stays zero.
 */
#include <mach/kern_return.h>
#include <mach/kmod.h>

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

int
__llvm_profile_write_buffer_internal(char *buffer, const char *data_begin, const char *data_end,
    const char *counters_begin, const char *counters_end, const char *bitmap_begin,
    const char *bitmap_end, const char *names_begin, const char *names_end)
{
	(void)buffer; (void)data_begin; (void)data_end; (void)counters_begin; (void)counters_end;
	(void)bitmap_begin; (void)bitmap_end; (void)names_begin; (void)names_end;
	return -1;
}
