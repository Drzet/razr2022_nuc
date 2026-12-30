// SPDX-License-Identifier: GPL-2.0-only
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "oneli_policy.h"
#include "oneli_auto.h"

int main(void)
{
	struct reading s = {.main_mv=4100, .main_ma=869, .main_dc=310,
		.flip_mv=4035, .flip_dc=349, .soc=72, .flags=8,
		.usb_max_ma=3000, .usb_mv=8818, .online=1, .ready=1, .vbus=1};
	struct automatic a = {0}, b;
	struct demand d;
	int t;

	for (t = 0; t <= 250000; t += 1000) {
		assert(!auto_demand(&a, &s, &d, t));
		assert(!d.path && d.ma == (t < 15000 ? 0 : t < 195000 ? 300 :
			360 + 60 * ((t-195000) / 10000)));
		s.flip_ma = d.ma ? d.ma - 9 : 0;
		s.charge_state = !!d.ma * 2;
	}
	b = a;
	reset_cycle(&b, t);
	assert(!auto_demand(&b, &s, &d, t) && !d.ma && !d.path);
	s.main_ma = -10;
	for (t = 251000; t < 281000; t += 1000) {
		assert(!auto_demand(&a, &s, &d, t) && d.ma == 180 && d.input_ma == 200);
		s.flip_ma = 174;
	}
	assert(auto_demand(&a, &s, &d, t) && !d.ma);
	reset_cycle(&a, t);
	assert(a.policy.usb_stops == 1);
	s.vbus = 0;
	assert(auto_demand(&a, &s, &d, t+1000) && !d.path);
	s.online = s.charge_state = s.flip_ma = 0;
	s.main_mv = 3900;
	s.main_ma = -136;
	for (t = 290000; t <= 330000; t += 1000) {
		assert(!auto_demand(&a, &s, &d, t));
		assert(!d.ma && d.path == (t < 305000 ? ISOLATE : t < 315000 ? RESISTIVE : BOTH));
		use_moved(&a.use, d.path, t);
		s.flip_ma = -10 * d.path;
	}
	assert(!a.policy.usb_stops);
	b = a;
	s.vbus = s.online = 1;
	assert(auto_demand(&a, &s, &d, t) && !d.ma && !d.path);
	s.vbus = s.online = 0;
	s.flip_ma = -1500;
	assert(!strcmp(auto_demand(&b, &s, &d, t), "protection") && !d.path);
	puts("PASS normal kernel automatic charge, use, restart qualification, deficit, unplug, replug and OCP");
	/* Full ramp and the three-second gauge tail after a thermal step. */
	a = (struct automatic){0};
	s = (struct reading){.main_mv=4100, .main_ma=869, .main_dc=310,
		.flip_mv=4035, .flip_dc=349, .soc=72, .flags=8,
		.usb_max_ma=3000, .usb_mv=8818, .online=1, .ready=1, .vbus=1};
	for (t = 0; t <= 350000; t += 1000) {
		assert(!auto_demand(&a, &s, &d, t));
		s.flip_ma = d.ma ? d.ma - 9 : 0;
		s.charge_state = !!d.ma * 2;
	}
	assert(d.ma == 1200 && d.input_ma == 1200);
	s.cooling = 3;
	assert(!auto_demand(&a, &s, &d, 351000) && d.ma == 300);
	for (t = 351001; t < 354000; t += 17)
		assert(!auto_demand(&a, &s, &d, t) && d.ma == 300);
	assert(!strcmp(auto_demand(&a, &s, &d, 354000), "flip-current"));
	s.flip_ma = 290;
	assert(!auto_demand(&a, &s, &d, 354001) && d.ma == 300);
	s.flip_mv = 4300;
	assert(!strcmp(auto_demand(&a, &s, &d, 355000), "paired-gap") && !d.ma);
	reset_cycle(&a, 355000);
	s.flip_mv = 4035;
	s.charge_state = s.flip_ma = 0;
	s.main_ma = -10;
	for (t = 356000; t < 400000; t += 1000)
		assert(!auto_demand(&a, &s, &d, t) && !d.ma && !a.policy.deficit_until_ms);
	assert(!a.policy.usb_stops);
	s.main_ma = 869;
	assert(!auto_demand(&a, &s, &d, t) && !d.ma);
	assert(!auto_demand(&a, &s, &d, t+15000) && d.ma == 300);
	puts("PASS 1200 mA ramp, delayed current, paused deficit and fresh qualification");
	/* Replay reported values. Voltage for the 127 mV boundary is constructed,
	 * since the two terminal readings were not reported for that moment.
	 */
	a = (struct automatic){.mode=WALL, .stage={.ma=480}, .previous=480, .seen=1};
	s = (struct reading){.main_mv=4453, .main_ma=2052, .main_dc=310,
		.flip_mv=4409, .flip_ma=474, .flip_dc=330, .soc=80, .flags=8,
		.usb_max_ma=3000, .usb_mv=8818, .online=1, .ready=1, .vbus=1,
		.charge_state=2};
	assert(!auto_demand(&a, &s, &d, 259000) && d.ma == 480);
	s.main_mv = 4387;
	assert(ocv_gap(&s) == 127);
	assert(!auto_demand(&a, &s, &d, 260000) && d.ma == 300);
	assert(!auto_demand(&a, &s, &d, 261000) && d.ma == 300);
	b = a;
	assert(!strcmp(auto_demand(&b, &s, &d, 263000), "flip-current"));
	s.flip_ma = 291;
	assert(!auto_demand(&a, &s, &d, 263000) && d.ma == 300);
	s.main_mv = 4601;
	assert(auto_demand(&a, &s, &d, 264000) && !d.ma);
	s.main_mv = 4453;
	s.flip_mv = 4480;
	s.flip_ma = 0;
	assert(!strcmp(auto_demand(&a, &s, &d, 265000), "full") && !d.ma);
	reset_cycle(&a,265000);
	s.charge_state = 0;
	s.flip_mv = 4280;
	assert(!auto_demand(&a, &s, &d, 290000) && !d.ma && a.policy.full);
	s.flip_mv--;
	assert(!auto_demand(&a, &s, &d, 291000) && !d.ma && !a.policy.full);
	assert(!auto_demand(&a, &s, &d, 306000) && d.ma == 300);
	s.usb_max_ma = 500;
	assert(!auto_demand(&a, &s, &d, 307000) && d.input_ma == 200 && d.ma == 180);
	s.usb_max_ma = 399;
	assert(!strcmp(auto_demand(&a, &s, &d, 308000), "usb-limit") && !d.ma);
	a = (struct automatic){.mode=USE_PACK, .use={.path=BOTH}};
	s = (struct reading){.main_mv=4100, .main_ma=-100, .main_dc=310,
		.flip_ma=-150, .flip_dc=318, .soc=75, .flags=8};
	for (int gap = -43; gap <= 21; gap++) {
		s.flip_mv = 4100 + gap;
		assert(ocv_gap(&s) == gap);
		assert(!auto_demand(&a, &s, &d, 400000+gap) && d.path == BOTH);
	}
	puts("PASS 4453 mV, 127 mV step, 474 mA tail, full/recharge, input caps and signed gaps");
}
