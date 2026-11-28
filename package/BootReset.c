// SPDX-License-Identifier: BSD-2-Clause-Patent
// Minimal boot-reset board glue: the 27 bring-up does not hand the reboot
// reason cell to userland yet, so every query reports "not available".
int
boot_reset_probe(char *buffer, unsigned size)
{
	(void)buffer;
	(void)size;
	return -1;
}

int
boot_reset_bootloader(char *buffer, unsigned size)
{
	(void)buffer;
	(void)size;
	return -1;
}

int
boot_reset_mark_bootloader(char *buffer, unsigned size)
{
	(void)buffer;
	(void)size;
	return -1;
}

int
boot_reset_watchdog(unsigned seconds, char *buffer, unsigned size)
{
	(void)seconds;
	(void)buffer;
	(void)size;
	return -1;
}
