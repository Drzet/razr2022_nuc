// SPDX-License-Identifier: GPL-3.0-or-later
/*
 * oneli-fp-enrol: first enrolment, guided. Needs the RPMB service (rpmb.c) running.
 *
 *   oneli-fp-enrol TA_DIR check        keymaster, its key to the fingerprint TA. Nothing is written
 *   oneli-fp-enrol TA_DIR enrol STATE  make the identity, enrol ONE finger, then test that finger
 *                                      and other fingers. WRITES to RPMB, cannot be undone
 *   oneli-fp-enrol TA_DIR match STATE  ten touches of the saved finger. Makes nothing new
 *
 * "T" lines are for the owner, "S" lines are the result. No image, template, token or
 * secret is printed.
 */
#include <errno.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "fpc_tee.h"

static uint32_t matched;
static int answered, taken;

static void out(char kind, const char *fmt, ...)
{
	va_list ap;

	va_start(ap, fmt);
	printf("%c ", kind);
	vprintf(fmt, ap);
	putchar('\n');
	va_end(ap);
}

static void log_line(const char *l) { printf("engine: %s\n", l); }

static void event(void *u, fpc_event e, int left, uint32_t id)
{
	(void)u;
	switch (e) {
	case FPC_WAIT_FINGER_UP: out('T', "   lift the finger"); break;
	case FPC_FINGER_NEEDED: out('T', ">> rest the finger on the power button, do not press"); break;
	case FPC_CAPTURE_GOOD: out('T', "   read, lift the finger"); break;
	case FPC_RETRY_INSUFFICIENT:
	case FPC_RETRY_PARTIAL:
	case FPC_RETRY_TRY_AGAIN: out('T', "   not enough of the finger, lift it and try again"); break;
	case FPC_RETRY_TOO_FAST: out('T', "   too short, rest it a second"); break;
	case FPC_RETRY_IMAGER_DIRTY: out('T', "   wipe the button and try again"); break;
	case FPC_ENROL_PROGRESS: taken++; out('T', "   part %d saved, at most %d more", taken, left); break;
	case FPC_TIMEOUT: out('T', "   no touch seen"); break;
	case FPC_MATCH: matched = id; answered = 1; break;
	case FPC_NO_MATCH: matched = 0; answered = 1; break;
	default: break;
	}
}

/* N answered touches. Returns how many matched, or -1 if the sensor failed or nobody touched. */
static int touches(fpc_tee *t, int n, const char *which)
{
	int hits = 0;

	for (int i = 1, tries = 0; i <= n && tries < 3 * n; tries++) {
		int r;

		out('T', "%s, touch %d of %d", which, i, n);
		answered = 0;
		r = fpc_tee_identify(t, 60, 3);
		if (r == -EAGAIN)
			continue;
		if (r || !answered)
			return -1;
		out('T', "   %s", matched ? "RECOGNISED" : "not recognised");
		hits += matched != 0;
		i++;
	}
	return hits;
}

int main(int argc, char **argv)
{
	int enrol = argc == 4 && !strcmp(argv[2], "enrol"), check = argc == 3 && !strcmp(argv[2], "check");
	int match = argc == 4 && !strcmp(argv[2], "match");
	uint32_t ids[25], id = 0;
	int r, own, other, bad;
	fpc_tee *t;

	if (!enrol && !check && !match) {
		fprintf(stderr, "usage: oneli-fp-enrol TA_DIR check | enrol STATE_DIR | match STATE_DIR\n");
		return 2;
	}
	setvbuf(stdout, NULL, _IOLBF, 0);
	setenv("ONELI_TEE_ROUTE", "qcomtee", 1);
	setenv("ONELI_GK_CREATE", enrol ? "1" : "0", 1);
	fpc_tee_set_log(log_line);
	if (fpc_tee_open(&t, argv[1], check ? NULL : argv[3], 0)) {
		out('S', "open failed");
		return 1;
	}
	out('S', "keymaster key accepted by the fingerprint application");
	if (check) {
		fpc_tee_close(t);
		return 0;
	}
	fpc_tee_set_callback(t, event, NULL);
	r = fpc_tee_list(t, ids, 25);
	if (r < 0) {
		out('S', "database failed");
		goto fail;
	}
	if (match) {
		if (r != 1) {
			out('S', "no saved finger");
			goto fail;
		}
		out('T', "Ten touches, ALL with the finger you saved. Lay it flat and centred, as when saving.");
		own = touches(t, 10, "SAVED finger");
		fpc_tee_close(t);
		out('S', "saved_finger %d of 10 recognised", own);
		out('S', "match_test %s", own < 9 ? "FAILED" : "PASS");
		return own < 9;
	}
	if (!r) {
		out('T', "Now one finger is saved. Always the SAME finger, move it a little each time.");
		r = fpc_tee_enrol(t, &id, 60);
		out('S', "enrol %s, %d parts", r == 0 ? "ok" : r == 1 ? "refused, no accepted token" : "failed", taken);
		if (r)
			goto fail;
	} else {
		out('S', "enrol ok, already done in this start");
	}
	r = fpc_tee_db_check(t);
	out('S', "stored %d finger, loaded again", r);
	if (r != 1)
		goto fail;
	own = touches(t, 5, "The SAME finger");
	out('S', "same_finger %d of 5 recognised", own);
	out('T', "Now OTHER fingers, a different one each time. They must not be recognised.");
	other = own < 0 ? -1 : touches(t, 5, "ANOTHER finger");
	out('S', "other_fingers %d of 5 recognised", other);
	bad = own < 4 || other != 0;
	fpc_tee_close(t);
	out('S', "enrol_test %s", bad ? "FAILED" : "PASS");
	return bad;
fail:
	fpc_tee_close(t);
	out('S', "enrol_test FAILED");
	return 1;
}
