// SPDX-License-Identifier: GPL-2.0-only
/* Runs the real driver code (polling, steps, stops, writes) against a model of
 * both packs, the switches and the charger. test-policy cuts the functions out
 * of oneli_flip.c into driver.inc. A model, not a measurement: resistances and
 * voltages are from the first charge, 29 December (#58).
 */
#include <assert.h>
#include <errno.h>
#include <math.h>
#include <stdarg.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
typedef long long s64;
typedef int16_t s16;
typedef long ssize_t_;
#define ssize_t ssize_t_
#define container_of(p, t, m) ((t *)((char *)(p) - offsetof(t, m)))
#define to_delayed_work(w) ((struct delayed_work *)(w))
#define BIT(n) (1 << (n))
#define min(a, b) ((a) < (b) ? (a) : (b))
#define max(a, b) ((a) > (b) ? (a) : (b))
#define max_t(t, a, b) max((t)(a), (t)(b))
#define msecs_to_jiffies(x) (x)
#define mutex_lock(x) ((void)(x))
#define mutex_unlock(x) ((void)(x))
struct mutex { int x; };
struct work_struct { int x; };
struct delayed_work { struct work_struct work; s64 due; };
struct device { int x; };
struct i2c_client { struct device dev; int addr; };
struct gpio_desc { int val; };
struct notifier_block { int x; };
struct power_supply { int main; };
struct device_attribute { int x; };
union power_supply_propval { int intval; };
enum power_supply_property { POWER_SUPPLY_PROP_PRESENT, POWER_SUPPLY_PROP_VOLTAGE_NOW,
	POWER_SUPPLY_PROP_CURRENT_NOW, POWER_SUPPLY_PROP_TEMP, POWER_SUPPLY_PROP_ONLINE,
	POWER_SUPPLY_PROP_CURRENT_MAX, POWER_SUPPLY_PROP_INPUT_CURRENT_LIMIT };
static int system_unbound_wq;

static s64 tick, watch_look;
static bool watch_on, verbose;
static bool gauge_dead;
static char lastwhy[64], firstwhy[64];
static int pauses;
static int reg[16];
static struct gpio_desc line[3];
static double soc_m, soc_f, slow;	/* percent, percent, slow part in mV */
static double im, jf, vm, vf;		/* mA into each pack, terminal mV */
static double load = 350, wall, dip, heat = 350;
static double sum, shown;		/* the gauge gives the average of its last second */
static int usb = 700, phase_ms;
static bool vbus;

static s64 clock_ms(void) { return tick; }
#define ktime_get_boottime() 0
#define ktime_to_ms(x) (clock_ms() + (x))
static s64 oneli_watchcat_age_ms(void) { return watch_on ? tick - watch_look : -1; }
#define symbol_get(x) (watch_on ? &x : NULL)
#define symbol_put(x) ((void)0)
static void mod_delayed_work(int q, struct delayed_work *w, s64 d) { (void)q; w->due = tick + d; }
static void queue_delayed_work(int q, struct delayed_work *w, s64 d) { if (w->due < 0) mod_delayed_work(q, w, d); }
static void power_supply_changed(struct power_supply *p) { (void)p; }
static int gpiod_set_value_cansleep(struct gpio_desc *g, int v) { g->val = v; return 0; }
static int gpiod_get_value_cansleep(struct gpio_desc *g) { return g->val; }
static bool sysfs_streq(const char *a, const char *b) { return !strcmp(a, b); }
static void say(const char *fmt, ...)
{
	char buf[1024], *p;
	va_list ap;

	va_start(ap, fmt);
	vsnprintf(buf, sizeof(buf), fmt, ap);
	va_end(ap);
	if (!strncmp(buf, "flip-pause", 10))
		pauses++;
	p = strstr(buf, "flip-stop reason=");
	if (p) {
		sscanf(p + 17, "%63s", lastwhy);
		if (!firstwhy[0] && !strstr(buf, "requested=0"))
			strcpy(firstwhy, lastwhy);
	}
	if (verbose && strncmp(buf, "flip-step", 9) && strncmp(buf, "flip-budget", 11))
		printf("%7.1f %.150s\n", tick / 1000., buf);
}
#define dev_info(d, ...) ((void)(d), say(__VA_ARGS__))
#define dev_warn(d, ...) ((void)(d), say(__VA_ARGS__))
#define dev_warn_ratelimited dev_warn
#define dev_err_ratelimited dev_warn
static struct power_supply sup[2] = { { 1 }, { 0 } };
static struct power_supply *power_supply_get_by_name(const char *n) { return &sup[!!strstr(n, "-usb")]; }
static void power_supply_put(struct power_supply *p) { (void)p; }
static int power_supply_get_property(struct power_supply *p, enum power_supply_property prop,
				     union power_supply_propval *v)
{
	switch (prop) {
	case POWER_SUPPLY_PROP_PRESENT: v->intval = 1; break;
	case POWER_SUPPLY_PROP_ONLINE: v->intval = vbus; break;
	case POWER_SUPPLY_PROP_TEMP: v->intval = 310; break;
	case POWER_SUPPLY_PROP_VOLTAGE_NOW: v->intval = p->main ? (int)vm * 1000 : 8800000; break;
	case POWER_SUPPLY_PROP_CURRENT_NOW: v->intval = p->main ? (int)im * 1000 : usb * 1000; break;
	default: v->intval = 3000000;
	}
	return 0;
}
static int i2c_smbus_read_word_data(struct i2c_client *c, int r)
{
	(void)c;
	if (gauge_dead)
		return -EIO;
	switch (r) {
	case 0x04: return (int)vf;
	case 0x10: return (uint16_t)(int)shown;
	case 0x1c: return (int)soc_f;
	case 0x06: return 0x188;
	default: return 2731 + (int)heat;
	}
}
static bool charging(void) { return vbus && line[0].val && (reg[1] & 0x10) && (reg[2] & 63); }
static int i2c_smbus_read_byte_data(struct i2c_client *c, int r)
{
	(void)c;
	if (r == 8)
		return vbus ? 0xa4 | (charging() ? 0x10 : 0) : 0;
	if (r == 10)
		return vbus ? 0x80 : 0;
	if (r == 14)
		return 0x80;
	return r == 9 ? 0 : reg[r];
}
static int i2c_smbus_write_byte_data(struct i2c_client *c, int r, int v) { (void)c; reg[r] = v; return 0; }
struct flip;
static struct flip *me;
#define dev_get_drvdata(d) ((void)(d), sup)
#define power_supply_get_drvdata(p) ((void)(p), me)
typedef int irqreturn_t;
#define IRQ_HANDLED 1
#include "oneli_control.h"
#include "driver.inc"

static struct flip f;
static double peak_low, peak_high, peak_charge, back;

static void physics(double ms)
{
	double ef = 4077 + (soc_f - 75) * 14, em = 4010 + (soc_m - 69) * 12, rf = .55, rm = .15;
	double g = (line[1].val ? 1 / 4. : 0), out = 0, top;
	bool direct = line[2].val;

	/* What must never happen, in any run, at any moment */
	assert(!(line[0].val && (line[1].val || line[2].val)));
	assert(!line[0].val || f.step == CHARGE);
	assert(!line[2].val || f.step == PAIR_TEST);
	assert(!line[1].val || f.step == PAIR_TEST || f.step == LOW_TEST);
	assert((reg[2] & 63) <= 20);

	if (vbus) {
		im = wall - load - dip;
		vm = min(em + im * rm, 4400.);
		if (!g && !direct) {
			top = 3856 + 32 * (reg[4] >> 3) + 12;
			jf = charging() ? max(0., min((reg[2] & 63) * 60 * .97, (top - ef - slow) / rf)) : 0;
		} else {
			jf = g * (vm - ef) / (1 + g * rf);
		}
	} else {
		double gg = g + (direct ? 1 / .025 : 0);

		out = gg * (ef - slow - em + load * rm) / (1 + gg * (rf + rm));
		if (out < 0 && direct)
			out = g * (ef - slow - em + load * rm) / (1 + g * (rf + rm));
		jf = -out;
		im = -(load - out);
		vm = em + im * rm;
	}
	slow += (jf * .1 - slow) * ms / 60000;
	vf = ef + jf * rf + slow;
	soc_f += jf * ms / 3600000 / 712 * 100;
	soc_m += im * ms / 3600000 / 2800 * 100;
	if (line[2].val)
		peak_high = max(peak_high, -jf);
	else if (line[1].val)
		peak_low = max(peak_low, -jf);
	if (charging())
		peak_charge = max(peak_charge, jf);
	else
		back = max(back, jf);
}

static void run(s64 ms, bool fed)
{
	s64 end = tick + ms;

	while (tick < end) {
		tick += 50;
		physics(50);
		sum += jf / 20;
		if (tick % 1000 == phase_ms) {
			shown = sum;
			sum = 0;
		}
		if (fed && !(tick % 500)) {
			watch_look = tick;
			if (f.limit_ma)
				trial_store(NULL, NULL, "ping", 4);
		}
#define WORK(w, fn) do { if (f.w.due >= 0 && f.w.due <= tick) { f.w.due = -1; fn(&f.w.work); } } while (0)
		WORK(cutoff, cutoff);
		WORK(expiry, expire);
		WORK(poll, poll_pack);
	}
}

static void fresh_start(double m, double fl)
{
	static struct i2c_client chips[2];

	memset(&f, 0, sizeof(f));
	me = &f;
	f.sgm = &chips[0];
	f.bq = &chips[1];
	for (int i = 0; i < 3; i++) {
		f.gpio[i] = &line[i];
		line[i].val = 0;
	}
	f.ctl.pin = set_line;
	f.ctl.read = read_chip;
	f.ctl.write = write_chip;
	f.psy = sup;
	f.first_fault_read = true;
	f.poll.due = f.cutoff.due = f.expiry.due = -1;
	tick = 100000;
	reg[1] = 0x0a; reg[2] = 0x80; reg[4] = 0x79; reg[5] = 0x8d; reg[11] = 0x6c; reg[15] = 0x80;
	soc_m = m;
	soc_f = fl;
	slow = peak_low = peak_high = peak_charge = back = 0;
	vbus = gauge_dead = false;
	load = 350;
	wall = 2300;
	dip = 0;
	heat = 350;
	usb = 700;
	sum = shown = 0;
	pauses = 0;
	lastwhy[0] = firstwhy[0] = 0;
	watch_on = true;
	watch_look = tick;
	assert(!inhibit(&f.ctl));
	physics(1);
	mod_delayed_work(0, &f.poll, 0);
	run(4000, true);
}

static bool begin(const char *cmd)
{
	bool ok = trial_store(NULL, NULL, cmd, strlen(cmd)) > 0;

	firstwhy[0] = 0;
	return ok;
}
#define OFF() assert(!line[0].val && !line[1].val && !line[2].val && !(reg[1] & 0x10) && !(reg[2] & 63))

int main(int argc, char **argv)
{
	(void)argv;
	verbose = argc > 1;
	setvbuf(stdout, NULL, _IONBF, 0);

	/* The planned session: flip 75 %, main 69 %, as on 29 December */
	fresh_start(69, 75);
	assert(eligible(&f) == 1 && !begin("paired") && !begin("start") && f.step == LOCKED);
	run(2000, true);
	assert(begin("resistor"));
	run(38000, true);
	OFF();
	assert(f.step == CHECK_OFF && peak_low > 5 && peak_low < 100 && !peak_high);
	run(5000, true);
	assert(begin("paired"));
	run(214000, true);
	OFF();
	assert(f.step == PLUG_IN && peak_high > 50 && peak_high < 600 && back < 5);
	printf("use:     resistor %.0f mA, direct %.0f mA of 350 mA load\n", peak_low, peak_high);
	run(20000, true);
	assert(!(eligible(&f) & 1));
	vbus = true;
	run(5000, true);
	assert(eligible(&f) == 2 && begin("start"));
	run(170000, true);
	assert(peak_charge > 280 && peak_charge < 300);
	run(434000, true);
	OFF();
	assert(f.step == FINISHED && !strcmp(firstwhy, "ten-minutes") && !eligible(&f));
	printf("charge:  up to %.0f mA, %d pauses, flip %.0f %%, main %.0f %%\n", peak_charge, pauses, soc_f, soc_m);

	/* The main pack level with the flip pack: larger steps are allowed */
	fresh_start(80, 70);
	assert(!eligible(&f));
	vbus = true;
	run(5000, true);
	assert(eligible(&f) == 2 && begin("start"));
	run(604000, true);
	OFF();
	assert(f.step == FINISHED && peak_charge > 400 && peak_charge < 1214);
	printf("steps:   up to %.0f mA, %d pauses\n", peak_charge, pauses);

	/* The first charge again. The gap ends it after minutes, now as a pause */
	fresh_start(58, 74);
	wall = 2350;
	vbus = true;
	run(5000, true);
	assert(begin("start"));
	run(604000, true);
	OFF();
	assert(f.step == FINISHED && pauses >= 1);
	printf("replay:  %d pauses, reached the end\n", pauses);

	/* The main pack dips for a second, ten times. At most a pause, no end */
	fresh_start(80, 70);
	vbus = true;
	run(5000, true);
	assert(begin("start"));
	for (int i = 0; i < 10; i++) {
		dip = 2500;
		run(1500, true);
		dip = 0;
		run(50000, true);
		assert(f.step == CHARGE);
	}
	assert(charging());
	/* Review: the gauge lags. Lower the current at every moment of its second */
	for (int how = 0; how < 3; how++) {
		for (phase_ms = 0; phase_ms < 1000; phase_ms += 50) {
			fresh_start(80, 70);
			vbus = true;
			run(5000, true);
			assert(begin("start"));
			run(300000, true);
			assert(f.step == CHARGE && f.ctl.applied.ma > 400);
			if (how == 0)
				soc_m -= 25;
			else if (how == 1)
				heat = 425;
			else
				usb = 2850;
			run(8000, true);
			assert(f.step == CHARGE && f.ctl.applied.ma <= 300);
			/* The excuse for the old current lasts three seconds only */
			assert(now_ms() >= f.lower_until);
		}
	}
	phase_ms = 0;
	/* Review: a waiting charge draws nothing, a weak charger must not end it */
	fresh_start(58, 74);
	vbus = true;
	run(5000, true);
	assert(begin("start"));
	while (!pauses && f.step == CHARGE)
		run(1000, true);
	dip = 2500;
	run(60000, true);
	assert(f.step == CHARGE && !charging());
	dip = 0;
	run(90000, true);
	assert(f.step == CHARGE);

	fresh_start(80, 70);
	vbus = true;
	run(5000, true);
	assert(begin("start"));
	run(60000, true);
	/* A weak charger for good: charging is off after 30 s at the latest */
	dip = 2500;
	run(33000, true);
	assert(!charging());
	run(100000, true);
	OFF();

	/* Largest differences: direct up to 400 mV, above that resistor only */
	for (int m = 66; m >= 20; m -= 2) {
		for (load = 0; load < 2600; load += 500) {
			double was = load;

			fresh_start(m, 75);
			load = was;
			if (!begin("resistor"))
				continue;
			run(38000, true);
			if (f.step != CHECK_OFF)
				continue;
			run(5000, true);
			if (begin("paired"))
				run(214000, true);
			OFF();
			assert(peak_high < 1200 && back < 100);
		}
	}
	/* Nearly even packs: ends by itself or never connects, flip not charged */
	for (double m = 73.2; m < 76; m += .2) {
		fresh_start(m, 75);
		load = 20;
		if (begin("resistor"))
			run(38000, true);
		OFF();
		assert(f.step != ABORTED && back < 40);
	}

	/* Faults while both paths are closed */
	static const char *const fault[] = { "power", "supervisor", "watchcat", "gauge", "stop", "off" };
	for (int i = 0; i < 6; i++) {
		s64 t;

		fresh_start(69, 75);
		assert(begin("resistor"));
		run(38000, true);
		run(5000, true);
		assert(begin("paired"));
		run(60000, true);
		assert(line[2].val);
		t = tick;
		if (i == 0) {
			vbus = true;
			chip_irq(0, &f);
		} else if (i == 1) {
			while (line[2].val && tick < t + 9000) {
				run(50, false);
				watch_look = tick;
			}
		} else if (i == 2) {
			watch_look = tick - 2500;
			run(1050, false);
		} else if (i == 3) {
			gauge_dead = true;
		} else if (i == 4) {
			trial_store(NULL, NULL, "stop", 4);
		} else {
			watch_on = false;
		}
		while (line[2].val && tick < t + 9000)
			run(50, i != 1 && i != 2);
		OFF();
		assert(tick - t <= 3100);
		printf("%-10s off after %lld ms, %s\n", fault[i], tick - t, firstwhy);
		run(5000, true);
		assert(f.step == ABORTED && !eligible(&f) && !begin("start") && !begin("resistor"));
		OFF();
	}
	puts("PASS real driver code against the model of both packs");
	return 0;
}
