// SPDX-License-Identifier: GPL-2.0-only
/* Runs the real driver code (polling, steps, stops, writes) against a model of
 * both packs, the switches and the charger. Extended from margay4-flip3/sim.c. check cuts the functions out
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
static bool watching, verbose;
static bool gauge_dead;
static double r_flip = .55;
static int delay_read, delay_confirm;
static char lastwhy[64], firstwhy[64];
static int pauses;
static int reg[16], history_once;
static struct gpio_desc line[3];
static double soc_m, soc_f, slow;	/* percent, percent, slow part in mV */
static double im, jf, vm, vf;		/* mA into each pack, terminal mV */
static double load = 350, wall, dip, heat = 350;
static double sum, shown;		/* the gauge gives the average of its last second */
static int phase_ms, limit = 3000;
static bool vbus;

static s64 clock_ms(void) { return tick; }
#define ktime_get_boottime() 0
#define ktime_to_ms(x) (clock_ms() + (x))
static s64 oneli_watchcat_age_ms(void) { return watching ? tick - watch_look : -1; }
#define symbol_get(x) (watching ? &x : NULL)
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
	case POWER_SUPPLY_PROP_CURRENT_NOW: assert(p->main); v->intval = (int)im * 1000; break;
	default: v->intval = limit * 1000;
	}
	return 0;
}
static int i2c_smbus_read_word_data(struct i2c_client *c, int r)
{
	(void)c;
	tick += delay_read; delay_read = 0;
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
	if (r == 2) { tick += delay_confirm; delay_confirm = 0; }
	if (r == 8)
		return vbus ? 0xa4 | (charging() ? 0x10 : 0) : 0;
	if (r == 10)
		return (vbus ? 0x80 : 0) | reg[10];
	if (r == 14)
		return 0x80;
	if (r == 9 && history_once) {
		int v = history_once;

		history_once = 0;
		return v;
	}
	return reg[r];
}
static int i2c_smbus_write_byte_data(struct i2c_client *c, int r, int v) { (void)c; reg[r] = v; return 0; }
struct flip;
static struct flip *me;
#define dev_get_drvdata(d) ((void)(d), sup)
#define power_supply_get_drvdata(p) ((void)(p), me)
typedef int irqreturn_t;
#define IRQ_HANDLED 1
#include "oneli_control.h"
#define dev_info_ratelimited dev_info
#define msleep(ms) ((void)(ms))
#define cancel_delayed_work_sync(w) ((w)->due = -1)
static int wdd;
static int core_start(int *unused) { watch_look = tick; watching = true; return 0; }
static int core_ping(int *unused) { assert(watching); watch_look = tick; return 0; }
static int core_stop(int *unused) {
	assert(!line[0].val && !line[1].val && !line[2].val && !(reg[1] & 0x30) && !(reg[2] & 63));
	watching = false;
	return 0;
}
#include "driver.inc"

static struct flip f;
static double peak_low, peak_high, peak_charge, back;

static void physics(double ms)
{
	double ef = 4077 + (soc_f - 75) * 14, em = 4010 + (soc_m - 69) * 12, rf = r_flip, rm = .15;
	double g = (line[1].val ? 1 / 4. : 0), out = 0, top;
	bool direct = line[2].val;

	/* What must never happen, in any run, at any moment */
	assert(!(line[0].val && (line[1].val || line[2].val)));
	assert(!line[0].val || f.cycle.mode == WALL);
	assert(!line[2].val || f.cycle.mode == USE_PACK);
	assert(!line[1].val || f.cycle.mode == USE_PACK);
	assert(!(direct || g || line[0].val) || (f.authorized && !f.suspended));
	assert(!line[0].val || watching);
	assert(!(direct || g) || !watching);
	if (charging())
		assert(((reg[0] & 31) + 1) * 100 <= limit / 2);
	assert((reg[2] & 63) <= 20);

	if (vbus) {
		im = wall - load - dip;
		vm = min(em + im * rm, 4453.);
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
	soc_m = min(100., soc_m); soc_f = min(100., soc_f);
	if (line[2].val)
		peak_high = max(peak_high, -jf);
	else if (line[1].val)
		peak_low = max(peak_low, -jf);
	if (charging())
		peak_charge = max(peak_charge, jf);
	else
		back = max(back, jf);
}

static void run(s64 ms)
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
#define WORK(w, fn) do { if (f.w.due >= 0 && f.w.due <= tick) { f.w.due = -1; fn(&f.w.work); } } while (0)
		if (watching) assert(tick - watch_look <= 2500);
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
	f.poll.due = f.expiry.due = -1;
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
	limit = 3000;
	sum = shown = 0;
	pauses = 0;
	lastwhy[0] = firstwhy[0] = 0;
	watching = false;
	f.ready = true;
	watch_look = tick;
	assert(!inhibit(&f.ctl));
	physics(1);
	mod_delayed_work(0, &f.poll, 0);
	run(4000);
}

static void off(void)
{
	assert(!watching && !line[0].val && !line[1].val && !line[2].val);
	assert(!(reg[1] & 0x30) && !(reg[2] & 63));
}

static void cable(bool on)
{
	vbus = on;
	chip_irq(0, &f);
	run(2000);
	off();
}

int main(void)
{
	for (phase_ms = 0; phase_ms < 1000; phase_ms += 50) {
		fresh_start(62, 75);
		run(60000);
		off();
		assert(!strcmp(pack_state(&f), "disabled"));
		assert(!set_enabled(&f, true));
		run(22000);
		assert(line[1].val && !line[2].val);
		run(300000);
		assert(peak_low > 0 && peak_high > 0 && line[2].val);
		cable(true);
		run(300000);
		assert(peak_charge >= 290 && !f.latched);
		assert(!set_enabled(&f, false));
		off();
		run(20000);
		off();
		assert(!set_enabled(&f, true));
		run(24000);
		assert(charging());
		assert(!quiesce(&f, false));
		off();
		assert(set_enabled(&f, true) < 0);
		f.suspended = false;
		refresh(&f);
		run(24000);
		assert(charging());
		gauge_dead = true;
		run(2000);
		off();
		assert(!strcmp(pack_state(&f), "unavailable"));
		gauge_dead = false;
		run(30000);
		assert(charging());
		cable(false);
		assert(!quiesce(&f, true));
		off();
		assert(set_enabled(&f, true) < 0);
	}
	printf("PASS 20 gauge phases, disable, suspend, missing gauge, replug, shutdown\n");
	phase_ms = 950;
	fresh_start(60, 74);
	assert(!set_enabled(&f, true));
	for (int i = 0; i < 8; i++) {
		load = i % 2 ? 460 : 320;
		run(1200000);
		cable(true);
		run(600000);
		assert(!f.latched);
		cable(false);
	}
	assert(peak_low > 0 && peak_high > 0 && peak_charge >= 290);
	printf("PASS four hours, eight plug cycles. Model peaks resistor %.0f direct %.0f charge %.0f mA\n",
	       peak_low, peak_high, peak_charge);
	fresh_start(64, 74);
	assert(!set_enabled(&f, true));
	run(40000);
	assert(line[2].val);
	/* Inject a persistent reversed gauge reading on a closed path. */
	for (int i = 0; i < 3; i++) {
		shown = 20;
		poll_pack(&f.poll.work);
	}
	off();
	run(2000);
	assert(!strcmp(pack_state(&f), "paused"));
	run(72000);
	off();
	run(20000);
	assert(line[2].val);
	tick += expiry_ms(&f) + 1;
	expire(&f.expiry.work);
	off();
	fresh_start(60, 0);
	assert(!set_enabled(&f, true));
	run(120000);
	off();
	cable(true);
	run(120000);
	off();
	puts("PASS evened-out hold, retry, expiry and empty pack");
	/* Lower simulated series resistance to exercise the use-current trip
	 * under 3 A total load. This is a stress case, not a pack estimate.
	 */
	fresh_start(64, 74);
	assert(!set_enabled(&f, true));
	run(60000);
	assert(line[2].val && !watching && f.interval_ms == 10000);
	r_flip = .23;
	for (int i = 0; i < 2; i++) {
		load = 3000;
		run(1500);
		assert(shown <= -1200 && shown > -1500);
		refresh(&f);
		run(1500);
		off();
		assert(!f.latched && f.failures == i + 1);
		load = 350;
		run(10000);
		off();
		run(40000);
		assert(line[2].val && !watching);
	}
	r_flip = .55;
	/* A blocked worker still has independent expiry on a live kernel.
	 * With all work frozen the pins remain driven until Linux resumes.
	 */
	tick += 30000;
	assert(line[2].val && !watching);
	expire(&f.expiry.work);
	off();
	run(45000);
	assert(line[2].val && !f.latched);
	cable(true);
	run(30000);
	assert(charging() && watching && f.interval_ms == 1000);
	delay_read = 1500;
	run(2000);
	off();
	assert(!f.latched && !delay_read);
	run(55000);
	assert(charging() && watching);
	delay_confirm = 1500;
	run(2000);
	off();
	assert(!f.latched && !delay_confirm);
	run(55000);
	assert(charging() && watching);
	watch_look = tick - 2500;
	poll_pack(&f.poll.work);
	off();
	assert(!f.latched && !strcmp(f.reason, "permission-ended"));
	run(60000);
	assert(charging() && watching);
	reg[2] ^= 1;
	run(1500);
	off();
	assert(f.latched);
	puts("PASS charge-only watchcat, steady 10 s, two 3 A peaks, frozen poll, 1.5 s reads, real readback fault");
	/* Inject live and historical REG09 input fault, REG0A ACOV and
	 * a source redetection between two polls. Each must inhibit first. */
	for (int event = 0; event < 8; event++) {
		fresh_start(62, 75);
		assert(!set_enabled(&f, true));
		cable(true);
		run(25000);
		assert(charging() && watching);
		switch (event) {
		case 0: reg[9] = 0x10; break;
		case 1: history_once = 0x10; break;
		case 2: reg[10] = 4; break;
		case 3: reg[0] ^= 1; break;
		case 4: reg[9] = 0x18; break; /* battery OVP as well */
		case 5: reg[0] ^= 1; reg[2] ^= 1; break;
		case 6: reg[0] ^= 0x81; break; /* HiZ changed too */
		case 7: reg[10] = 4; reg[9] = 0x20; break;
		}
		poll_pack(&f.poll.work);
		off();
		assert(f.latched == (event >= 4));
		reg[9] = reg[10] = 0;
		run(7000);
		off();
		run(20000);
		if (event < 4)
			assert(charging() && watching);
		else
			off();
		assert(!set_enabled(&f, false));
		off();
	}
	fresh_start(62, 75);
	assert(!set_enabled(&f, true));
	cable(true);
	run(25000);
	assert(charging());
	vbus = false;
	history_once = 0x10;
	refresh(&f);
	run(3000);
	off();
	run(45000);
	assert(!f.latched && line[2].val && !watching);
	assert(!set_enabled(&f, false));
	off();
	puts("PASS input fault, ACOV, input limit retry, unplug to use, mixed faults and HiZ latch");
}
