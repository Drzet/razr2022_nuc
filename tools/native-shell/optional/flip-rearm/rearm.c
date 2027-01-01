// SPDX-License-Identifier: GPL-2.0-only
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "oneli_policy.h"
#include "oneli_auto.h"

int main(void)
{
	struct automatic a = {0};
	struct reading s = { .main_mv=4320, .main_ma=100, .main_dc=300,
		.flip_mv=4340, .flip_dc=300, .soc=95, .flags=8, .full_mah=400,
		.online=1, .vbus=1, .ready=1, .usb_max_ma=3000, .usb_mv=8800 };
	struct demand d;
	int t;

	for (int cause = 0; cause < 4; cause++) {
		struct reading r = s;
		a = (struct automatic){.mode=WALL, .previous=300};
		if (!cause) r.done = 1;
		if (cause == 1) r.soc = 100;
		if (cause == 2) r.flags |= 512;
		if (cause == 3) r.flip_mv = 4480;
		assert(!strcmp(auto_demand(&a, &r, &d, 1000), "full"));
		assert(!d.ma && !d.path && a.policy.full == (1 << cause));
		reset_cycle(&a, 1000);
		r = s;
		r.flip_mv = 4100;
		for (t = 2000; t <= 662000; t += 1000)
			assert(!auto_demand(&a, &r, &d, t) && !d.ma && a.policy.full);
	}
	puts("PASS all four immediate stops, no pulse in 11 min below 4280 mV");
	/* 200 mA for 360 s = 20 mAh, 5% of captured 400. */
	s.online = s.vbus = 0;
	s.full_mah = 300;
	s.flip_ma = -200;
	s.soc = 96;
	a.mode = USE_PACK;
	a.use.path = BOTH;
	for (t = 663000; t <= 843000; t += 1000)
		account_full(&a, &s, t);
	assert(a.policy.used_ma_ms == 36000000 && a.policy.reference_mah == 400);
	reset_cycle(&a, t);
	assert(a.policy.full);
	a.mode = USE_PACK;
	a.use.path = BOTH;
	account_full(&a, &s, 1200000);
	account_full(&a, &s, 1300000);
	assert(a.policy.used_ma_ms == 36000000);
	for (t = 1301000; t <= 1480000; t += 1000)
		account_full(&a, &s, t);
	assert(a.policy.full && a.policy.used_ma_ms == 72000000);
	reset_cycle(&a, t);
	s.flip_ma = 0;
	s.online = s.vbus = 1;
	for (; t <= 1560000; t += 1000)
		assert(!auto_demand(&a, &s, &d, t) && !d.ma && a.policy.full);
	s.soc = 95;
	for (; t <= 1700000; t += 1000) {
		s.done = t == 1610000;
		assert(!auto_demand(&a, &s, &d, t));
		assert(!!a.policy.full == (t < 1671000));
		assert(d.ma == (t < 1686000 ? 0 : 300));
	}
	puts("PASS cable, reset, missing time, fixed FCC, 96%, interrupted clear, 60+15 s above 4280");
	a = (struct automatic){.mode=USE_PACK, .use={.path=BOTH}};
	s.online = s.vbus = 0;
	s.done = 1;
	s.full_mah = 0;
	s.flip_ma = -200;
	account_full(&a, &s, 1);
	s.done = 0;
	for (t = 1001; t <= 500001; t += 1000)
		account_full(&a, &s, t);
	assert(a.policy.full && !a.policy.used_ma_ms);
	s.full_mah = 400;
	account_full(&a, &s, t);
	account_full(&a, &s, t+1000);
	s.flip_ma = 100;
	account_full(&a, &s, t+2000);
	assert(a.policy.used_ma_ms == 100000);
	puts("PASS missing reference and signed reversal");
}
