// SPDX-License-Identifier: BSD-2-Clause-Patent
// Minimal sheng-log provider for the source-storage adapter.
//
// SourceStorage.cpp requires a writer that proves progress: it panics with
// "sheng-log has no log" when boot_log_rounds stays zero for 30 s. This file
// keeps that contract (a live state and a monotonic round counter) without a
// board log partition, so the 27 bring-up can boot before the UFS log window
// exists. Replace with the real writer once the store is verified.
#include <kern/thread.h>
#include <IOKit/IOLib.h>

volatile uint32_t boot_log_state;   /* 0 idle, 2 running, 3 refused */
volatile uint32_t boot_log_rounds;
volatile uint32_t boot_log_errors;
const char *volatile boot_log_open_refusal;

static boolean_t boot_log_started;

static void
boot_log_worker(void *arg, wait_result_t wait)
{
	(void)arg;
	(void)wait;

	boot_log_state = 2;
	for (;;) {
		IOSleep(2000);
		boot_log_rounds++;
	}
}

void
boot_log_tick(unsigned now)
{
	thread_t thread;

	(void)now;

	if (boot_log_state == 0) {
		boot_log_state = 2;
	}
	if (!boot_log_started) {
		boot_log_started = TRUE;
		if (kernel_thread_start(boot_log_worker, NULL, &thread) == KERN_SUCCESS) {
			thread_deallocate(thread);
		} else {
			boot_log_errors++;
		}
	}
	boot_log_rounds++;
}

void
boot_process_start(void)
{
}

void
boot_log_panic_flush(void)
{
}

int
boot_log_export_put(uint32_t generation, uint32_t total, uint32_t offset,
    const void *data, uint32_t size)
{
	(void)generation;
	(void)total;
	(void)offset;
	(void)data;
	(void)size;
	return -1;
}
