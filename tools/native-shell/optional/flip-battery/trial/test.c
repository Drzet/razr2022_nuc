// SPDX-License-Identifier: GPL-2.0-only
/* Exercise the same decision and actuator functions compiled into the module. */
#include <assert.h>
#include <errno.h>
#include <stdio.h>
#include <string.h>
#include "oneli_control.h"

static const struct reading nominal = {
	.main_mv = 3800, .main_dc = 250, .flip_mv = 3800, .flip_dc = 250,
	.soc = 50, .flags = 8, .usb_ma = 300, .usb_max_ma = 2700,
	.usb_mv = 5000, .online = 1, .ready = 1, .vbus = 1,
};

static struct demand once(struct reading s)
{
	struct protection p = { 0 };

	return decide(&p, &s, 0);
}

static void boundaries(void)
{
	struct reading s = nominal;
	struct protection p = { 0 };
	int g;

	s.flip_ma = -49;
	s.main_ma = 49;
	assert(ocv_gap(&s) == 3);
	s.flip_ma = 49;
	s.main_ma = -49;
	assert(ocv_gap(&s) == -3);
	s = nominal;
	for (g = -1000; g <= 1000; g++) {
		assert(paired_limit(g) == 300 * ((g <= 60) + (g <= 90) +
						 (g <= 120) + (g <= 150)));
	}
	s.flip_mv = 4600;
	assert(!decide(&p, &s, 1).ma && p.reason == OVP);
	s.flip_mv = 3800;
	s.flip_ma = 1500;
	assert(!decide(&p, &s, 11).ma && p.reason == OCCP);
	s.flip_ma = 0;
	assert(!decide(&p, &s, 60010).ma);
	assert(decide(&p, &s, 60011).ma == 1200 && !p.reason);
	s.online = s.vbus = 0;
	s.flip_ma = -1500;
	assert(!decide(&p, &s, 70000).path && p.reason == OCP);
	s.flip_ma = 0;
	assert(!decide(&p, &s, 129999).path);
	assert(decide(&p, &s, 130000).path == ISOLATE);
	s.flip_ma = -1600;
	assert(protected_now(&p, &s, 140000));
	s = nominal;
	assert(protected_now(&p, &s, 140001) && p.locked);
	assert(!decide(&p, &s, 240001).ma);
	p = (struct protection){ 0 };
	s.done = 1;
	assert(!decide(&p, &s, 140002).ma);
	s.done = 0;
	s.flip_mv = s.main_mv = 4280;
	assert(!decide(&p, &s, 140003).ma);
	s.flip_mv = s.main_mv = 4279;
	assert(decide(&p, &s, 140004).ma == 840);
}

static void envelope(void)
{
	struct reading s = nominal;
	struct demand d;
	int dc, mv, budget, k;

	for (dc = -10; dc <= 460; dc++) {
		s.flip_dc = dc;
		for (mv = 2999; mv <= 4481; mv++) {
			s.main_mv = mv > 4400 ? 4400 : mv;
			s.flip_mv = mv;
			d = once(s);
			assert(!d.path && d.ma % 60 == 0);
			if (dc < 0 || dc >= 450 || mv < 3000 || mv >= 4480) {
				assert(!d.ma);
				continue;
			}
			assert(d.ma > 0 && d.ma <= 1200);
			assert(d.target_mv <= 4480 && d.target_mv > mv);
			if (dc < 100)
				assert(d.ma == (mv < 4200 ? 300 : 180));
			else if (dc < 150)
				assert(d.ma == (mv < 4430 ? 660 : 420));
			else {
				int limit = mv < 4250 ? 1200 : mv < 4300 ? 840 : 660;
				int heat = dc < 360 ? 1200 : dc < 390 ? 900 : dc < 420 ? 600 : 300;
				int gap = mv > 4460 ? 900 : 1200;

				if (limit > heat)
					limit = heat;
				assert(d.ma == (limit > gap ? gap : limit));
			}
		}
	}
	s = nominal;
	for (budget = -300; budget <= 2000; budget++) {
		s.usb_max_ma = s.usb_ma + budget;
		d = once(s);
		assert(!d.path && d.ma <= 1200);
		assert(d.input_ma % 100 == 0);
		if (budget < 400)
			assert(!d.ma && !d.input_ma);
		else
			assert(d.input_ma <= budget && d.ma <= budget);
	}
	s = nominal;
	for (k = 0; k <= 4; k++) {
		s.cooling = k;
		assert(once(s).ma == 1200 - k * 300);
	}
#define BLOCKED(field, val) do { s = nominal; s.field = val; d = once(s); \
	assert(!d.ma && !d.path); } while (0)
	BLOCKED(flags, 0);
	BLOCKED(flags, 0x28);
	BLOCKED(flags, 0x18);
	BLOCKED(flags, 0x208);
	BLOCKED(flags, 0x8008);
	BLOCKED(flags, 0x4008);
	BLOCKED(usb_mv, 0);
	BLOCKED(usb_ma, -1);
	BLOCKED(main_dc, 450);
	BLOCKED(flip_ma, 1215);
	BLOCKED(main_mv, 0);
	BLOCKED(ready, 0);
	BLOCKED(vbus, 0);
	BLOCKED(soc, 101);
#undef BLOCKED
	s = nominal;
	s.online = s.vbus = 0;
	s.main_mv = 3500;
	for (mv = 3400; mv <= 4400; mv++) {
		s.flip_mv = mv;
		d = once(s);
		assert(!d.ma && !d.path);
	}
}

static void trial(void)
{
	struct reading s = nominal;
	struct protection p = { 0 };
	struct demand d;
	int i, t = 10000;

	assert(!trial_limit_ma(-1, 300000) && !trial_limit_ma(2, 300000));
	assert(!trial_limit_ma(1, 0) && !trial_limit_ma(1, 300001));
	assert(!trial_limit_ma(1, 1200000) && trial_limit_ma(1, 300000) == 300);
	s.usb_max_ma = 1500;
	for (i = 0; i < 4; i++, t += 211000) {
		d = decide(&p, &s, t - 1000);
		assert(d.ma == 600);
		cap_trial(&d, 300);
		assert(d.ma == 300 && d.input_ma == 300);
		if (i % 2)
			s.usb_ma = 1301;
		else
			s.main_ma = -50;
		assert(decide(&p, &s, t).ma == (i % 2 ? 180 : 600));
		for (int j = 1; j < 30; j++)
			assert(decide(&p, &s, t + j * 1000).ma);
		assert(decide(&p, &s, t + 29999).ma);
		assert(!decide(&p, &s, t + 30000).ma);
		assert(p.usb_stops == (unsigned int)i + 1);
		s.usb_ma = 300;
		s.main_ma = 0;
		interrupted(&p, t + 30001);
		assert(!decide(&p, &s, t + 209999).ma);
	}
	assert(!decide(&p, &s, 3600000).ma);
	s.online = 0;
	assert(!decide(&p, &s, 3601000).ma);
	s.online = 1;
	assert(!decide(&p, &s, 3602000).ma);
	s.online = s.vbus = 0;
	assert(!decide(&p, &s, 3603000).ma);
	s.online = s.vbus = 1;
	s.usb_max_ma = 700;
	d = decide(&p, &s, 3604000);
	cap_trial(&d, 300);
	assert(d.ma == 180 && d.input_ma == 200);
}

static void dips(void)
{
	struct protection p = { 0 };
	struct reading s = nominal;
	unsigned int seed, rate, i;
	struct demand d;

	s.main_ma = -50;
	assert(!once(s).ma);
	s.main_ma = 0;
	s.usb_max_ma = 1500;
	assert(decide(&p, &s, 0).ma == 600);
	s.usb_ma = 1250;
	assert(decide(&p, &s, 10).input_ma == 200);
	s.usb_ma = 1500;
	assert(decide(&p, &s, 100).ma == 180);
	s.usb_ma = 300;
	s.main_ma = -50;
	assert(decide(&p, &s, 30099).ma == 180);
	s.main_ma = 0;
	assert(decide(&p, &s, 30100).ma == 180 && !p.deficit_until_ms);
	s.main_ma = -50;
	assert(decide(&p, &s, 30101).ma == 180);
	assert(!decide(&p, &s, 60101).ma && p.usb_stops == 1);

#define IMMEDIATE(field, value) do { \
	p = (struct protection){ 0 }; s = nominal; \
	assert(decide(&p, &s, 0).ma); s.main_ma = -50; \
	assert(decide(&p, &s, 1000).ma); s.field = value; \
	d = decide(&p, &s, 1001); \
	assert(!d.ma && !d.path && !p.deficit_until_ms && !p.usb_stops); \
} while (0)
	IMMEDIATE(online, 0);
	IMMEDIATE(vbus, 0);
	IMMEDIATE(ready, 0);
	IMMEDIATE(usb_ma, 0);
	IMMEDIATE(usb_max_ma, 0);
	IMMEDIATE(usb_mv, 4400);
	IMMEDIATE(flip_dc, 450);
	IMMEDIATE(main_dc, 450);
	IMMEDIATE(flip_ma, 1500);
	IMMEDIATE(flags, 0);
	IMMEDIATE(cooling, 4);
#undef IMMEDIATE
	for (rate = 1; rate <= 22; rate = rate == 1 ? 5 : 22) {
		seed = 58;
		s = nominal;
		p = (struct protection){ 0 };
		for (i = 0; i < 7200; i++) {
			seed = 1664525U * seed + 1013904223U;
			s.main_ma = i && seed % 100 < rate ? -50 : 0;
			d = decide(&p, &s, i * 1000);
			cap_trial(&d, 300);
			assert(d.ma == 300 && !p.usb_stops);
		}
		if (rate == 22)
			break;
	}
}

static void review(void)
{
	struct protection p = { 0 };
	struct reading s = nominal;
	int i, included;

	s.usb_max_ma = 1500;
	for (included = 0; included <= 1; included++) {
		p = (struct protection){ 0 };
		s.usb_ma = 300;
		for (i = 0; i < 600; i++) {
			struct demand d = decide(&p, &s, i * 1000);

			assert(d.ma == 600 && d.input_ma == 600);
			s.usb_ma = 300 + included * d.input_ma;
		}
		s.usb_ma = 1400;
		assert(decide(&p, &s, 600000).ma == 180);
		s.usb_ma = 300;
		assert(decide(&p, &s, 601000).ma == 180 && !p.usb_stops);
	}
	s.online = s.vbus = 0;
	s.flip_mv += 300;
	assert(!decide(&p, &s, 602000).path);
	assert(!decide(&p, &s, 616999).path);
	assert(decide(&p, &s, 617000).path == RESISTIVE);
	assert(decide(&p, &s, 632000).path == RESISTIVE);
	s.flip_mv = 3820;
	assert(decide(&p, &s, 633000).path == BOTH);
	s.flip_mv = 3806;
	assert(decide(&p, &s, 634000).path == BOTH);
	s.flip_mv = 3800;
	assert(!decide(&p, &s, 635000).path);
	s.flip_mv = 3820;
	assert(!decide(&p, &s, 660000).path);
	assert(retry_delay(0) == 1000 && retry_delay(4) == 16000);
	assert(retry_delay(5) == 30000 && retry_delay(65535) == 30000);
}

/* Deliberately limited to bus and pin transactions. No electrical model. */
struct bus {
	struct control ctl;
	int reg[16], gpio[LINE_COUNT], ops, fail, writes, corrupt;
};

static int pin(struct control *c, enum line id, int val)
{
	struct bus *b = (struct bus *)c;

	if (++b->ops == b->fail)
		return -EIO;
	if (val && id == CE) {
		assert(!b->gpio[LOW_LOAD] && !b->gpio[HIGH_LOAD]);
		assert(b->reg[ENABLE] & 16);
		assert(b->reg[FCC] > 0 && b->reg[FCC] <= 20);
	} else if (val) {
		assert(!b->gpio[CE] && !(b->reg[ENABLE] & 16));
		assert(id != HIGH_LOAD || b->gpio[LOW_LOAD]);
	}
	b->gpio[id] = val;
	b->writes++;
	return 0;
}

static int rd(struct control *c, int reg)
{
	struct bus *b = (struct bus *)c;

	return ++b->ops == b->fail ? -EIO : b->reg[reg];
}

static int wr(struct control *c, int reg, int val)
{
	struct bus *b = (struct bus *)c;

	if (++b->ops == b->fail)
		return -EIO;
	assert(!b->gpio[CE]);
	b->reg[reg] = val ^ (reg == b->corrupt ? 1 : 0);
	b->writes++;
	return 0;
}

static const struct bus init = {
	.ctl = { .read = rd, .write = wr, .pin = pin },
	.reg = { [STATUS1] = 4, [STATUS2] = 128, [TIMERS] = 0x9f,
		 [FCC] = 34, [ENABLE] = 0x1a },
	.corrupt = -1,
};

static void off(struct bus *b)
{
	assert(!b->gpio[CE] && !b->gpio[LOW_LOAD] && !b->gpio[HIGH_LOAD]);
	assert(!(b->reg[ENABLE] & 16) && !b->reg[FCC]);
}

static int faults(struct demand d)
{
	struct bus b = init;
	int i, n;

	if (d.path)
		b.reg[STATUS2] = 0;
	assert(!apply_demand(&b.ctl, d));
	n = b.ops;
	for (i = 1; i <= n; i++) {
		b = init;
		if (d.path)
			b.reg[STATUS2] = 0;
		b.fail = i;
		assert(apply_demand(&b.ctl, d) < 0);
		off(&b);
	}
	return n;
}

int main(void)
{
	struct demand d = once(nominal), link = { .path = BOTH };
	int trim[] = { 0, 8, -8, -16 }, mv[] = { 4248, 4296, 4344, 4480 };
	struct bus b = init;
	int k, n, code, actual, writes;

	boundaries();
	envelope();
	review();
	trial();
	dips();
	n = faults(d) + faults(link);
	{
		struct demand capped = d;
		struct bus trial_bus = init;

		cap_trial(&capped, trial_limit_ma(1, 300000));
		assert(!apply_demand(&trial_bus.ctl, capped));
		assert(trial_bus.gpio[CE]);
		assert((trial_bus.reg[FCC] & 0x3f) == 5);
		assert((trial_bus.reg[INPUT] & 0x1f) == 2);
		n += faults(capped);
	}
	for (k = 0; k < 4; k++) {
		d.target_mv = mv[k];
		assert(!apply_demand(&b.ctl, d));
		code = b.reg[FLOAT_V] >> 3;
		actual = (code == 15 ? 4352 : 3856 + code * 32) + trim[b.reg[TRIM] >> 6];
		assert(actual == mv[k] && b.gpio[CE]);
		assert(b.reg[TIMERS] == 0x8d && b.reg[INPUT] == 11);
		writes = b.writes;
		assert(!apply_demand(&b.ctl, d) && b.writes == writes);
	}
	b.reg[STATUS2] = 0;
	assert(!apply_demand(&b.ctl, link) && b.gpio[HIGH_LOAD]);
	b.reg[STATUS2] = 128;
	assert(!apply_demand(&b.ctl, d) && b.gpio[CE]);
	b.reg[FCC] = 34;
	assert(apply_demand(&b.ctl, d) < 0);
	off(&b);
	b = init;
	b.corrupt = FLOAT_V;
	assert(apply_demand(&b.ctl, d) < 0);
	off(&b);
	d.path = BOTH;
	assert(apply_demand(&b.ctl, d) < 0);
	off(&b);
	printf("PASS: policy, voltage encodings, transitions, reset and %d single I/O failures\n", n);
	return 0;
}
