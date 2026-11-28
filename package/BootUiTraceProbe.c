// SPDX-License-Identifier: BSD-2-Clause-Patent
// No-op UI trace probe (see BootProcessProbe.c).
void
boot_ui_trace_tick(unsigned now)
{
	(void)now;
}

int
boot_ui_trace_active(void)
{
	return 0;
}
