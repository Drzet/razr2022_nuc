/* SPDX-License-Identifier: GPL-2.0-only */
/* Separate immutable calibration entry; never the diagnostic entry. */
#include "core.h"
enum { CONTROL_SECONDS = 379 };
/* Manifest discriminator retained even under --gc-sections. Not a runtime option. */
static const char control_marker[] __attribute__((used, retain)) =
    "N1_CALIBRATION_379_SECONDS";
#include "fixed.h"
