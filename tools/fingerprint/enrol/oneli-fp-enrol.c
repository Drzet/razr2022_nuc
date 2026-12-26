// SPDX-License-Identifier: GPL-3.0-or-later
/*
 * oneli-fp-enrol: first enrolment, guided. Needs the RPMB service (rpmb.c) running.
 *
 *   oneli-fp-enrol TA_DIR check        keymaster, its key to the fingerprint TA. Nothing is written
 *   oneli-fp-enrol TA_DIR enrol STATE  make the identity, enrol ONE finger, then test that finger
 *                                      and other fingers. WRITES to RPMB, cannot be undone
 *   oneli-fp-enrol TA_DIR match STATE  ten touches of the saved finger. Makes nothing new
 *   oneli-fp-enrol TA_DIR save STATE   delete the saved finger and save it again, guided by
 *                                      position. Uses the identity that exists, makes none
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
static int answered, taken, saving;

/* The sensor sees a small part of the finger. Two touches for each place. */
static const char *const place[] = {
	"the CENTRE, flat", "the CENTRE, flat", "the TIP", "the TIP", "the LEFT edge", "the LEFT edge",
	"the RIGHT edge", "the RIGHT edge", "LOWER, towards the joint", "LOWER, towards the joint",
	"the centre, finger turned a little LEFT", "the centre, finger turned a little LEFT",
	"the centre, finger turned a little RIGHT", "the centre, finger turned a little RIGHT",
	"between centre and tip", "between centre and left edge", "between centre and right edge",
	"the way you would unlock the phone", "the way you would unlock the phone", "the way you would unlock the phone",
};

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
	case FPC_FINGER_NEEDED:
		if (saving) {
			out('T', ">> %s. Rest it, do not press", place[taken < 20 ? taken : 19]);
			break;
		}
		out('T', ">> rest the finger on the power button, do not press"); break;
	case FPC_CAPTURE_GOOD: out('T', "   read, lift the finger"); break;
	case FPC_RETRY_INSUFFICIENT:
	case FPC_RETRY_PARTIAL:
	case FPC_RETRY_TRY_AGAIN: out('T', saving ? "   not enough seen, lift it, same place again" : "   not enough of the finger, lift it and try again"); break;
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

/* One guided save. 0, or what fpc_tee_enrol() returned. */
static int save(fpc_tee *t, int n)
{
	uint32_t id = 0;
	int r;

	taken = 0;
	saving = 1;
	r = fpc_tee_enrol(t, &id, 60);
	saving = 0;
	/* The application stops early when it has seen enough. */
	out('S', "save %d %s, %d touches, %s", n, r == 0 ? "ok" : r == 1 ? "refused, no accepted token" : "failed", r ? taken : taken + 1,
	    r ? "-" : taken + 1 < 20 ? "complete" : "stopped at its limit");
	return r;
}

/* The finger is deleted and saved again. A second save only if the first is not enough. */
static int save_again(fpc_tee *t)
{
	int own, other;

	/* First see that saving is possible at all, then delete. */
	if (fpc_tee_authorize(t)) {
		out('S', "identity not accepted, the saved finger was not touched");
		return -1;
	}
	if (fpc_tee_clear(t))
		return -1;
	out('S', "old finger deleted");
	out('T', "Save ONE finger, always the SAME one. Each line says which part of it to use.");
	if (save(t, 1))
		return -1;
	own = touches(t, 5, "The SAVED finger");
	out('S', "after_save_1 %d of 5 recognised", own);
	if (own >= 0 && own < 5) {
		out('T', "Not enough yet. Once more with the SAME finger, that adds to what is saved.");
		if (save(t, 2))
			return -1;
		own = touches(t, 5, "The SAVED finger");
		out('S', "after_save_2 %d of 5 recognised", own);
	}
	if (own < 0)
		return -1;
	out('T', "Now five touches with fingers you did NOT save. They must not be recognised.");
	other = touches(t, 5, "A DIFFERENT finger");
	out('S', "other_fingers %d of 5 recognised", other);
	return own >= 4 && other == 0 ? 0 : 1;
}

int main(int argc, char **argv)
{
	int enrol = argc == 4 && !strcmp(argv[2], "enrol"), check = argc == 3 && !strcmp(argv[2], "check");
	int match = argc == 4 && !strcmp(argv[2], "match");
	uint32_t ids[25], id = 0;
	int r, own, other, bad;
	int again = argc == 4 && !strcmp(argv[2], "save");
	fpc_tee *t;

	if (!enrol && !check && !match && !again) {
		fprintf(stderr, "usage: oneli-fp-enrol TA_DIR check | enrol STATE_DIR | match STATE_DIR | save STATE_DIR\n");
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
	if (again) {
		bad = save_again(t);
		fpc_tee_close(t);
		out('S', "save_test %s", bad ? "FAILED" : "PASS");
		return bad != 0;
	}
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
