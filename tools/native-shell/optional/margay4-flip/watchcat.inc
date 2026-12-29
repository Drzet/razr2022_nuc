
/* SPDX-License-Identifier: GPL-2.0-only */
/* Added at the end of the private copy only. No command path. */
bool oneli_watchcat_active(void);
bool oneli_watchcat_active(void)
{
	return READ_ONCE(watching) && READ_ONCE(sh->state) == 1 &&
	       READ_ONCE(wdd.timeout) == 10 &&
	       ktime_ms_delta(ktime_get(), READ_ONCE(last_look)) < 2500;
}
EXPORT_SYMBOL_GPL(oneli_watchcat_active);
