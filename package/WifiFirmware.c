// SPDX-License-Identifier: BSD-2-Clause-Patent
// Minimal Wi-Fi firmware hook: no firmware is uploaded on the 27 bring-up.
int
wifi_firmware_present(void)
{
	return 0;
}

int
wifi_firmware_upload(void *context)
{
	(void)context;
	return -1;
}
