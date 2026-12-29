// SPDX-License-Identifier: GPL-2.0-only
#include <assert.h>
#include <stdio.h>
#include "oneli_policy.h"
#include "unattended.h"

int main(void)
{
	struct reading s = {.main_mv=4100, .main_ma=869, .main_dc=310,
		.flip_mv=4035, .flip_dc=349, .soc=72, .flags=8, .usb_ma=700,
		.usb_max_ma=3000, .usb_mv=8818, .online=1, .ready=1, .vbus=1};
	struct conditions c = {1,1,1,1,1,1,1,1,0,0};
	struct normal_gate g = {0}, copy;
	struct demand d;
	int ms;

	for (ms = 0; ms <= 15000; ms += 1000) {
		d = normal_charge(&g, c, s, ms);
		assert(d.ma == (ms == 15000 ? 300 : 0) && !d.path);
	}
#define STOP(field, v) do { struct conditions b = c; b.field = v; copy = g; \
	assert(!normal_charge(&copy, b, s, 16000).ma); } while (0)
	STOP(authorized, 0);
	STOP(normal_boot, 0);
	STOP(awake, 0);
	STOP(services_ready, 0);
	STOP(fresh, 0);
	STOP(watch_live, 0);
	assert(copy.fault);
	STOP(profile_verified, 0);
	assert(copy.fault);
	STOP(permanent_stop, 1);
	assert(copy.fault);
	copy = g;
	assert(!normal_charge(&copy, c, s, 18000).ma);
	s.main_ma = -20;
	for (ms = 16000; ms < 46000; ms += 1000)
		assert(normal_charge(&g, c, s, ms).ma);
	assert(!normal_charge(&g, c, s, ms).ma && g.policy.usb_stops == 1);
	s.main_ma = 869;
	assert(!normal_charge(&g, c, s, 47000).ma && !g.qualifying);
	s.vbus = 0;
	assert(!normal_charge(&g, c, s, 48000).ma && g.policy.usb_stops == 1);
	s.online = 0;
	assert(!normal_charge(&g, c, s, 49000).ma && !g.policy.usb_stops);
	puts("PASS offline normal-boot gate, suspend, shutdown, watchcat and deficit");
}
