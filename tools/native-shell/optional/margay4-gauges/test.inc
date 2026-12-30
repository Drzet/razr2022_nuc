// SPDX-License-Identifier: GPL-2.0-only
/* Included after the paired model. Use the actual property getter. */
enum {
	POWER_SUPPLY_SCOPE_DEVICE, POWER_SUPPLY_HEALTH_UNSPEC_FAILURE,
	POWER_SUPPLY_HEALTH_UNKNOWN, POWER_SUPPLY_STATUS_UNKNOWN,
	POWER_SUPPLY_STATUS_DISCHARGING, POWER_SUPPLY_STATUS_FULL,
	POWER_SUPPLY_STATUS_CHARGING, POWER_SUPPLY_STATUS_NOT_CHARGING
};
#include "getter.inc"

static int read_prop(enum power_supply_property key)
{
	union power_supply_propval value = { .intval = -1 };
	int ret = flip_property(f.psy, key, &value);

	return ret ? ret : value.intval;
}

static void unavailable(void)
{
	assert(read_prop(POWER_SUPPLY_PROP_CHARGE_FULL) == -ENODATA);
	assert(read_prop(POWER_SUPPLY_PROP_CHARGE_NOW) == -ENODATA);
	assert(read_prop(POWER_SUPPLY_PROP_CHARGE_FULL_DESIGN) == 712000);
}

int main(void)
{
	int bad[][2] = { { -EIO, 630 }, { 300, -EIO }, { 300, 0 },
			 { 700, 630 }, { 0xffff, 0xffff } };

	fresh_start(50, 79);
	assert(read_prop(POWER_SUPPLY_PROP_CHARGE_FULL_DESIGN) == 712000);
	assert(read_prop(POWER_SUPPLY_PROP_CHARGE_FULL) == 630000);
	assert(read_prop(POWER_SUPPLY_PROP_CHARGE_NOW) == 498000);
	for (unsigned int i = 0; i < sizeof(bad) / sizeof(*bad); i++) {
		rm = bad[i][0];
		fcc = bad[i][1];
		refresh(&f);
		run(100);
		unavailable();
		assert(read_prop(POWER_SUPPLY_PROP_CAPACITY) > 0);
		assert(!f.latched && !f.last_error);
		rm = 0;
		fcc = 650;
		refresh(&f);
		run(100);
		assert(read_prop(POWER_SUPPLY_PROP_CHARGE_NOW) == 0);
		assert(read_prop(POWER_SUPPLY_PROP_CHARGE_FULL) == 650000);
	}
	tick = f.last_ms + expiry_ms(&f);
	unavailable();
	rm = 498;
	fcc = 630;
	fresh_start(62, 75);
	assert(!set_enabled(&f, true));
	run(22000);
	assert(line[1].val);
	fcc_delay = 1500;
	run(2000);
	assert(!fcc_delay);
	off();
	unavailable();
	puts("PASS flip charge units, invalid pairs, errors, recovery, expiry and stalled FCC");
	paired_tests();
	return 0;
}
