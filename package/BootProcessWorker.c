// SPDX-License-Identifier: BSD-2-Clause-Patent
// No-op boot process worker (see BootProcessProbe.c).
void
boot_process_worker_tick(unsigned now)
{
	(void)now;
}

int
boot_process_worker_active(void)
{
	return 0;
}
