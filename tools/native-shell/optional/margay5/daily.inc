
// SPDX-License-Identifier: GPL-2.0-only
/* Included after the paired driver model. Keep the real poll, output
 * readbacks, charger state, deadlines and watchcat. The four rows are
 * observations from #58, not a continuous recording.
 */
static void sample_now(void)
{
	f.poll.due = -1;
	poll_pack(&f.poll.work);
}

static int evening(void)
{
	static const int log[][4] = {
		{4223, 1926, 4273, 20}, {4228, 1968, 4280, 25},
		{4249, 1967, 4293, 17}, {4246, 1955, 4294, 20},
	};
	int peak = 0;

	fresh_start(60, 70);
	assert(!set_enabled(&f, true));
	cable(true);
	for (int i = 0; i < 30 && !charging(); i++)
		run(1000);
	assert(charging() && watching && f.ctl.applied.ma == 300);
	firstwhy[0] = 0;
	for (int sec = 1; sec <= 1800; sec++) {
		const int *sample = log[(sec + 1) % 4];
		int command = f.ctl.applied.ma;

		tick += 1000;
		vm = sample[0];
		im = sample[1];
		/* Construct a lead-in from the reported 4103 mV at rest.
		 * From 75 s replay all four samples. After the ramp extrapolate
		 * the additional drop at 500 mOhm and respect the float target.
		 */
		shown = command * 97 / 100;
		vf = sec < 75 ? 4103 + 145 : sample[2] + (shown - 291) / 2;
		if (vf > f.ctl.applied.target_mv) {
			shown -= 2 * (vf - f.ctl.applied.target_mv);
			vf = f.ctl.applied.target_mv;
		}
		assert(shown > 0 && tick - watch_look <= 2500);
		sample_now();
		if (!charging()) {
			off();
			if (strcmp(lastwhy, "paired-gap"))
				return 1;
			printf("paired-gap at %d s\n", sec);
			return 42;
		}
		if (sec >= 75 && sec <= 78)
			assert(ocv_gap(&f.last) == sample[3]);
		assert(watching && !f.failures && !f.latched && !firstwhy[0]);
		peak = max(peak, f.ctl.applied.ma);
	}
	assert(peak > 300);
	printf("PASS 1800 s uninterrupted replay model, peak setting %d mA\n", peak);
	assert(!set_enabled(&f, false));
	off();
	return 0;
}

static void wall_start(void)
{
	fresh_start(62, 75);
	assert(!set_enabled(&f, true));
	cable(true);
	run(25000);
	assert(charging() && watching);
}

int main(int argc, char **argv)
{
	char buf[512];
	s64 last;
	int result = evening();

	if (argc > 1 || result)
		return result;
	wall_start();
	disagree = true;
	for (int i = 0; i < 6; i++) {
		sample_now();
		off();
		assert(f.fresh && !f.failures && !f.latched && !f.last_error);
		assert(f.poll.due == tick + 1000);
		monitor_show(NULL, NULL, buf);
		assert(!strncmp(buf, "v1 ", 3));
		tick += 1000;
	}
	disagree = false;
	run(14000);
	off();
	run(5000);
	assert(charging());
	last = f.last_ms;
	miss = true;
	sample_now();
	off();
	assert(f.fresh && f.last_ms == last && !f.failures && f.poll.due == tick + 1000);
	miss = false;
	run(14000);
	off();
	run(5000);
	assert(charging());
	miss = true;
	sample_now();
	run(1100);
	off();
	assert(!f.fresh && f.failures == 1 && f.last_error == -EAGAIN);
	miss = false;
	wall_start();
	heat = 450;
	sample_now();
	off();
	monitor_show(NULL, NULL, buf);
	assert(strstr(buf, " 450 310\n"));
	/* Protection still wins if an input transition coincides with
	 * overvoltage or a current trip. Never keep a partial reading.
	 */
	for (int event = 0; event < 3; event++) {
		wall_start();
		disagree = true;
		if (!event)
			vf = 4600;
		else
			shown = event == 1 ? 1500 : -1500;
		sample_now();
		off();
		assert(f.latched && !f.fresh && !strcmp(lastwhy, "protection"));
		disagree = false;
	}
	wall_start();
	disagree = fail_pin = true;
	sample_now();
	assert(f.retry_stop && f.latched && watching && !f.fresh);
	fail_pin = disagree = false;
	run(1500);
	off();
	assert(f.latched);
	puts("PASS cable changes, one and repeated misses, fresh qualification, heat, OVP, both current trips, failed inhibit");
	paired_tests();
	return 0;
}
