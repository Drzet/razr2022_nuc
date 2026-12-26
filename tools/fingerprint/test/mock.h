/* SPDX-License-Identifier: GPL-3.0-or-later */
#ifndef MOCK_H
#define MOCK_H
#include <stdint.h>
extern struct mock {
	char seen[8192];
	int no_qcomtee, no_qseecom, no_ta, no_sensor, sensor_on;
	uint32_t fail_target, fail_code;
	int env_result, open_result, load_result, lookup_ret, load_ret;	/* answers of the qcomtee loader */
	volatile int finger, level, armed;
	int capture, fingers, match, refuse_db, sticky;
	int updated, stores;	/* 11/5 reports a changed template; how often the database was taken out to be stored */
	int lift;	/* the finger leaves right after an image */
	int looks, nomatch;	/* match answers from the Nth look on; the status of a no match (0 or 4) */
	int km_version, km_refuse, authorised;	/* keymaster: application version (0 = 599), refused command */	/* sticky: an empty database still has its finger */
} mock;
void mock_edge(void);
void mock_finger(int on);
#endif
