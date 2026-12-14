/* SPDX-License-Identifier: GPL-2.0-only */
/* Standalone N1 source for offline compiler verification only.
 * Reuse the accepted implementation; old main and unused helpers are
 * discarded by function-section GC (verified by CI symbol inspection).
 * No packaging target or runtime configuration interface. */
#define main unused_round42_main
#include "../adapter-status/init.c"
#undef main
#include "../../tests/userspace/n1_consumer.h"
#include "handset.h"

int main(void)
{
    /* Keep exact prior host decoder source unchanged; not called at runtime. */
    (void)n1_host_slot;
    return handset_main();
}
