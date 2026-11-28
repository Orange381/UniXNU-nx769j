// SPDX-License-Identifier: BSD-2-Clause-Patent
// Minimal Bluetooth firmware hook: no firmware is uploaded on the 27 bring-up.
int
bluetooth_firmware_present(void)
{
	return 0;
}

int
bluetooth_firmware_upload(void *context)
{
	(void)context;
	return -1;
}
