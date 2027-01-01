// SPDX-License-Identifier: GPL-2.0-only
/* Runs after the actual extracted Margay6+#235 driver and the gauge tests. */
static struct reading normal_reading(void)
{
	return (struct reading) {
		.main_mv = 4000, .main_ma = 500, .main_dc = 350,
		.flip_mv = 4020, .flip_dc = 350, .soc = 60, .flags = 0x188,
		.online = 1, .vbus = 1, .ready = 1, .usb_max_ma = 3000,
		.usb_mv = 8800, .full_mah = 650,
	};
}

static void surface_policy_tests(void)
{
	struct reading s = normal_reading();
	struct protection p = {0};
	struct automatic a = {0};
	struct demand d;
	static const int caps[] = {1200, 900, 600, 300};

	for (int i = 0; i < 4; i++) {
		s.surface_cooling_state = i;
		assert(request_pack(&p, &s, 100000).ma == caps[i]);
	}
	s.surface_cooling_state = 1;
	s.flip_dc = 390;
	assert(request_pack(&p, &s, 100000).ma == 600);
	s.cooling = 3;
	assert(request_pack(&p, &s, 100000).ma == 300);
	s.flip_dc = 450;
	assert(!request_pack(&p, &s, 100000).ma);
	s = normal_reading();
	s.surface_cooling_state = 3;
	s.usb_max_ma = 400;
	assert(request_pack(&p, &s, 100000).ma == 180);
	s = normal_reading();
	s.surface_cooling_state = 1;
	s.flip_dc = 50;
	assert(request_pack(&p, &s, 100000).ma == 300);
	s = normal_reading();
	s.surface_cooling_state = 1;
	s.flip_mv = 4075; /* paired gap 105 mV */
	assert(request_pack(&p, &s, 100000).ma == 600);
	s = normal_reading();
	s.surface_cooling_state = 4;
	assert(!request_pack(&p, &s, 100000).ma);
	s = normal_reading();
	s.surface_cooling_state = 3;
	s.online = s.vbus = 0;
	s.main_ma = -500;
	p.initialized = 1;
	p.changed_ms = 1;
	s.flip_mv = 4050;
	assert(request_pack(&p, &s, 100000).path == RESISTIVE);

	/* Existing held stage is permanent for the charge, even if the
	 * service clears a step. An ordinary later cycle may ramp again.
	 */
	s = normal_reading();
	a.mode = WALL;
	a.previous = 900;
	a.seen = 1;
	a.stage.started = a.stage.stepped = 100000;
	a.stage.ma = 900;
	s.surface_cooling_state = 3;
	assert(!auto_demand(&a, &s, &d, 100100) && d.ma == 300);
	assert(a.stage.held);
	s.surface_cooling_state = 0;
	assert(!auto_demand(&a, &s, &d, 500000) && d.ma == 300);
	/* Full and USB latches survive all cycle resets, even with a
	 * surface step clearing. A normal complete unplug clears USB only.
	 */
	a.policy.full = 1;
	usb_charge_stopped(&a.policy, 500001);
	reset_cycle(&a, 500002);
	assert(a.policy.full && a.policy.usb_stops == 1);
	usb_unplugged(&a.policy);
	assert(a.policy.full && !a.policy.usb_stops);
	puts("PASS policy surface 0..3, all existing caps, discharge, held ramp and full latch");
}

/* Fixed mock measurements; no physical simulation or new phone logs.
 * All operations below enter the real poll/sysfs/stop callbacks.
 */
static int sample_main_ma = 500;
static void check_poll(void)
{
	tick += 1000;
	vm = 4000;
	vf = 4020;
	im = sample_main_ma;
	shown = charging() ? 100 : 0;
	soc_f = 60;
	f.poll.due = -1;
	poll_pack(&f.poll.work);
}
static void check_seconds(int n)
{
	while (n--)
		check_poll();
}

static void fresh_wall(void)
{
	sample_main_ma = 500;
	fresh_start(62, 60);
	assert(!set_enabled(&f, true));
	vbus = true;
	check_seconds(25);
	assert(charging() && watching && f.ctl.valid);
}
static ssize_t write_surface(const char *s)
{
	return surface_cooling_state_store(&f.sgm->dev, NULL, s, strlen(s));
}

static void surface_driver_tests(void)
{
	char buf[32];

	fresh_wall();
	/* Put the existing ramp at a reached 900 mA step to test the
	 * actual next poll and register verification, not only the pure cap.
	 */
	f.cycle.stage.ma = 900;
	check_poll();
	assert(f.ctl.applied.ma == 900 && (reg[2] & 63) == 15);
	assert(write_surface("4\n") < 0 && write_surface("-1\n") < 0 &&
	       write_surface("bad\n") < 0);
	assert(write_surface("3\n") == 2);
	assert(surface_cooling_state_show(&f.sgm->dev, NULL, buf) > 0 &&
	       !strcmp(buf, "3\n"));
	check_poll();
	assert(charging() && f.ctl.applied.ma == 300 && (reg[2] & 63) == 5);
	assert(f.cycle.stage.held);
	assert(write_surface("0\n") == 2);
	check_poll();
	assert(f.ctl.applied.ma == 300);
	assert(write_surface("2\n") == 2);
	/* No clearing on missing/contradictory samples, or disable alone. */
	gauge_dead = true;
	check_poll();
	assert(f.surface_cooling_state == 2);
	gauge_dead = false;
	assert(!set_enabled(&f, false));
	online_override = 1;
	vbus = false;
	check_seconds(3);
	assert(f.surface_cooling_state == 2);
	online_override = -1;
	check_seconds(3);
	assert(f.surface_cooling_state == 0);
	off();
	puts("PASS actual surface attribute, applied FCC lowering, missing/disagreement/unplug");
}

static void wait_requalify(void)
{
	unsigned long long deadline = f.cycle.policy.retry_usb_ms;

	while ((unsigned long long)tick + 1000 < deadline) {
		check_poll();
		assert(!charging() && !watching);
	}
	check_poll(); /* at deadline: start a new 15 s qualification */
	assert(!charging() && !watching && f.cycle.pending == WALL);
	check_seconds(14);
	assert(!charging() && !watching);
	check_seconds(4);
	assert(charging() && watching);
}

static void weak_driver_tests(void)
{
	unsigned long long deadline;
	unsigned int before;

	/* Low input while idle and during pending/lease join is not a stop. */
	fresh_start(62, 60);
	assert(!set_enabled(&f, true));
	vbus = true;
	usb_uv = 4499000;
	check_seconds(20);
	assert(!f.cycle.policy.usb_stops && !weak_lines && !charging());
	usb_uv = 4500000;
	for (int i = 0; i < 20 && !watching; i++)
		check_poll();
	assert(watching);
	assert(!charging());
	usb_uv = 4499000;
	check_poll();
	off();
	assert(!f.cycle.policy.usb_stops && !weak_lines);
	/* This could be the upper-bound failure, not a weak charger. */
	fresh_wall();
	usb_uv = 12000000;
	check_poll();
	assert(charging());
	usb_uv = 12001000;
	check_poll();
	off();
	assert(!f.cycle.policy.usb_stops && !weak_lines);
	fresh_wall();
	usb_uv = 4499000;
	check_poll();
	off();
	assert(f.cycle.policy.usb_stops == 1 && weak_lines == 1);
	deadline = f.cycle.policy.retry_usb_ms;
	assert(deadline == (unsigned long long)tick + 180000);
	/* Extra looks and supply notifications do not count again. */
	check_seconds(3);
	refresh(&f);
	check_poll();
	assert(f.cycle.policy.usb_stops == 1 && weak_lines == 1 &&
	       f.cycle.policy.retry_usb_ms == deadline);
	usb_uv = 8800000;
	assert(!quiesce(&f, false));
	f.suspended = false;
	refresh(&f);
	assert(f.cycle.policy.retry_usb_ms == deadline);
	wait_requalify();

	/* Deficit and sag spend the same cable-session budget. Test the
	 * 30 s boundary via valid active samples. */
	sample_main_ma = -1;
	check_seconds(10);
	assert(charging() && f.cycle.policy.deficit_until_ms);
	sample_main_ma = 500;
	check_poll();
	assert(charging() && !f.cycle.policy.deficit_until_ms &&
	       f.cycle.policy.usb_stops == 1);
	sample_main_ma = -1;
	check_poll();
	assert(charging());
	deadline = f.cycle.policy.deficit_until_ms;
	assert(deadline == (unsigned long long)tick + 30000);
	check_seconds(29);
	assert(charging() && f.cycle.policy.usb_stops == 1);
	check_poll();
	off();
	assert(f.cycle.policy.usb_stops == 2 && weak_lines == 2);
	sample_main_ma = 500;
	wait_requalify();
	for (unsigned int i = 3; i <= 4; i++) {
		usb_uv = 4499000;
		check_poll();
		off();
		assert(f.cycle.policy.usb_stops == i && weak_lines == i);
		usb_uv = 8800000;
		if (i == 3)
			wait_requalify();
	}
	assert(giveups == 1);
	check_seconds(220);
	assert(!charging() && !watching && f.cycle.policy.usb_stops == 4 &&
	       weak_lines == 4 && giveups == 1);
	assert(!set_enabled(&f, false));
	assert(!set_enabled(&f, true));
	check_seconds(20);
	off();
	assert(f.cycle.policy.usb_stops == 4);
	assert(!set_enabled(&f, false));
	online_override = 1;
	vbus = false;
	check_seconds(3);
	assert(f.cycle.policy.usb_stops == 4);
	online_override = -1;
	check_seconds(3);
	assert(!f.cycle.policy.usb_stops && !f.cycle.policy.retry_usb_ms);
	/* Failed inhibit during real stop keeps lease and actuator latch.
	 * Independent expiry retries isolation, not the counted charge. */
	fresh_wall();
	usb_uv = 4499000;
	fail_ce_off = true;
	check_poll();
	assert(f.retry_stop && f.latched && watching && !charging());
	before = f.cycle.policy.usb_stops;
	assert(before == 1);
	fail_ce_off = false;
	expire(&f.expiry.work);
	off();
	assert(f.latched && !f.retry_stop && f.cycle.policy.usb_stops == before);
	puts("PASS real sag/deficit shared count, 180s + qualification, fourth latch, failed inhibit/lease");
}

int main(void)
{
	surface_policy_tests();
	surface_driver_tests();
	weak_driver_tests();
	return gauge_tests();
}
