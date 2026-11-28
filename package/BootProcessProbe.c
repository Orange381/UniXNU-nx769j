// SPDX-License-Identifier: BSD-2-Clause-Patent
// No-op boot process probes: the 27 bring-up keeps the source-storage path
// buildable without the board's diagnostic pages.
void
boot_process_probe_tick(unsigned now)
{
	(void)now;
}

int
boot_process_probe_active(void)
{
	return 0;
}
