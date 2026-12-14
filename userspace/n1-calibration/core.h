/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef N1_CALIBRATION_CORE_H
#define N1_CALIBRATION_CORE_H
/* Unchanged accepted R42/N1/handset readers and worker helpers. */
#define main unused_round42_main
#include "../adapter-status/init.c"
#undef main
#include "../../tests/userspace/n1_consumer.h"
#include "../n1-handset/handset.h"
#endif
