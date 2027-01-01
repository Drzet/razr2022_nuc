// SPDX-License-Identifier: GPL-2.0-only
int main(int argc, char **argv)
{
	if (argc > 1)
		return daily(argc, argv);
	wall_start();
	soc_f = 100;
	sample_now();
	off();
	assert(f.cycle.policy.full && !strcmp(lastwhy, "full"));
	assert(!quiesce(&f, false));
	tick += 600000;
	f.suspended = false;
	soc_f = 92;
	refresh(&f);
	run(75000);
	off();
	assert(f.cycle.policy.full && !f.cycle.policy.used_ma_ms);
	cable(false);
	run(50000);
	assert(f.ctl.applied.path && f.cycle.policy.used_ma_ms > 0);
	cable(true);
	run(70000);
	off();
	assert(f.cycle.policy.full);
	assert(!set_enabled(&f, false));
	assert(!set_enabled(&f, true));
	run(70000);
	off();
	assert(f.cycle.policy.full);
	puts("PASS full latch in poll, suspend, short use, replug and disable/enable");
	return daily(argc, argv);
}
