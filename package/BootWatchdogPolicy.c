// SPDX-License-Identifier: BSD-2-Clause-Patent
// Minimal watchdog policy for the 27 bring-up: no policy is installed, so the
// board keeps whatever the firmware watchdog already started.
int
boot_watchdog_policy_install(void)
{
	return -1;
}

int
boot_watchdog_policy_tick(unsigned now)
{
	(void)now;
	return -1;
}
