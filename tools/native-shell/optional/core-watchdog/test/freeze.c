// SPDX-License-Identifier: GPL-2.0-only
/* Test only: every processor of Linux stands still, interrupts off. Nothing in Linux can help any more */
#include <linux/delay.h>
#include <linux/module.h>
#include <linux/stop_machine.h>
#include <linux/cpumask.h>
static int still(void *p)
{
	for (;;)
		cpu_relax();
	return 0;
}
static int __init freeze_init(void)
{
	pr_emerg("FROZEN\n");
	msleep(300);
	return stop_machine(still, NULL, cpu_online_mask);
}
module_init(freeze_init);
MODULE_DESCRIPTION("test");
MODULE_LICENSE("GPL");
