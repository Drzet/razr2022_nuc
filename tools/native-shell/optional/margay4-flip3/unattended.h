/* SPDX-License-Identifier: GPL-2.0-only */
/* Offline model only. No entry in options.sh. oneli_policy.h must come first. */
struct normal_gate {
	struct protection policy;
	unsigned long long started, last;
	int qualifying, active, fault;
};

struct conditions {
	int normal_boot, authorized, awake, services_ready;
	int watch_live, fresh, profile_verified, off_verified;
	int permanent_stop, hardware_fault;
};

/* Caller must inhibit on every zero return and latch a failed inhibit.
 * Recheck before each enabling write. No crossing from use to charge.
 */
static inline struct demand normal_charge(struct normal_gate *g,
					  struct conditions c, struct reading s,
					  unsigned long long ms)
{
	struct demand d = {0};
	int stale = (g->active || g->qualifying) &&
		    (ms < g->last || ms - g->last >= 3000);

	g->last = ms;
	if (c.permanent_stop || c.hardware_fault || !c.profile_verified ||
	    (!g->active && !c.off_verified) || (g->active && !c.watch_live))
		g->fault = 1;
	if (g->fault || !c.authorized || !c.normal_boot || !c.awake ||
	    !c.services_ready || !c.watch_live || !c.fresh || stale ||
	    s.flip_ma < -30 || s.flip_ma > (g->active ? 330 : 30))
		goto off;
	if (!s.online || !s.vbus) {
		if (!s.online && !s.vbus) {
			g->policy.usb_stops = 0;
			g->policy.retry_usb_ms = 0;
		}
		goto off;
	}
	if (!g->active) {
		struct protection check = g->policy;

		if (s.charge_state || !decide(&check, &s, ms).ma)
			goto off;
		if (!g->qualifying) {
			g->qualifying = 1;
			g->started = ms;
		}
		if (ms - g->started < 15000)
			return d;
	}
	d = decide(&g->policy, &s, ms);
	cap_trial(&d, 300);
	if (!d.ma || d.path != ISOLATE || g->policy.locked)
		goto off;
	g->qualifying = 0;
	if (g->active && d.ma > g->active)
		d.ma = g->active;
	g->active = d.ma;
	return d;
off:
	g->active = g->qualifying = 0;
	interrupted(&g->policy, ms);
	return (struct demand){0};
}
