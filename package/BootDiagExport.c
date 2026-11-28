// SPDX-License-Identifier: BSD-2-Clause-Patent
// Minimal boot diagnostic export: nothing to hand to userland yet.
int
boot_diag_export_ready(void)
{
	return 0;
}

unsigned
boot_diag_export_rows(char *buffer, unsigned size)
{
	(void)buffer;
	(void)size;
	return 0;
}
