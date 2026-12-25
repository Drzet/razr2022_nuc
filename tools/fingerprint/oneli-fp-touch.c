// SPDX-License-Identifier: GPL-3.0-or-later
/*
 * oneli-fp-touch: guided touch and capture test. Runs on OpenDuo's engine.
 *
 *   oneli-fp-touch TA_DIR sensor STATE_DIR   quiet check, five touches, empty database round trip
 *   oneli-fp-touch TA_DIR cover              touches while the cover touch controller is in use
 *
 * The image stays inside the trusted application, only its verdict comes out. No
 * enrolment, no matching, no Gatekeeper, no RPMB. STATE_DIR is in RAM and gets an
 * empty encrypted database. "T" lines are for the owner, "S" lines are the result.
 */
#include <errno.h>
#include <fcntl.h>
#include <glob.h>
#include <linux/input.h>
#include <pthread.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

#include "fpc_tee.h"

static int good, refused, missed;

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

static int irqs(void)
{
	FILE *f = fopen("/sys/devices/platform/fingerprint/irq_count", "r");
	int n = -1;

	if (f && fscanf(f, "%d", &n) != 1)
		n = -1;
	if (f)
		fclose(f);
	return n;
}

static void event(void *u, fpc_event e, int left, uint32_t id)
{
	(void)u; (void)left; (void)id;
	switch (e) {
	case FPC_WAIT_FINGER_UP: out('T', "   lift the finger"); break;
	case FPC_FINGER_NEEDED: out('T', ">> touch the power button now, rest the finger, do not press"); break;
	case FPC_CAPTURE_GOOD: good++; out('T', "   good, lift the finger"); break;
	case FPC_RETRY_INSUFFICIENT: refused++; out('T', "   too little seen, lift the finger"); break;
	case FPC_RETRY_PARTIAL: refused++; out('T', "   only part of the finger, lift it"); break;
	case FPC_RETRY_TOO_FAST: refused++; out('T', "   too short, rest it a second next time"); break;
	case FPC_TIMEOUT: missed++; out('T', "   no touch seen"); break;
	default: break;
	}
}

/* Until WANT good images, at most TRIES touches. 0, or -1 if the sensor failed. */
static int touches(fpc_tee *t, int want, int tries)
{
	int before = good, r;

	for (int i = 1; i <= tries && good - before < want && missed < 3; i++) {
		int n = irqs();

		out('T', "touch %d, %d good so far of %d", i, good - before, want);
		r = fpc_tee_capture(t, 30, 1);
		printf("touch=%d result=%d interrupts=%d\n", i, r, irqs() - n);
		if (r < 0 && r != -EAGAIN)
			return -1;
	}
	return 0;
}

/* Contacts and reports of the cover touch controller, counted all the time. */
static volatile int reports;
static void *cover_reader(void *fd)
{
	struct input_event e;

	while (read(*(int *)fd, &e, sizeof(e)) == sizeof(e))
		if (e.type == EV_SYN && e.code == SYN_REPORT)
			reports++;
	return NULL;
}

static int cover_open(void)
{
	char name[64], dev[64];
	glob_t g;
	int fd = -1;

	if (getenv("COVER_EVENT"))
		return open(getenv("COVER_EVENT"), O_RDONLY | O_CLOEXEC);
	if (glob("/sys/class/input/event*/device/name", 0, NULL, &g))
		return -1;
	for (size_t i = 0; i < g.gl_pathc && fd < 0; i++) {
		FILE *f = fopen(g.gl_pathv[i], "r");
		int n = -1;

		if (f && fgets(name, sizeof(name), f) && !strncmp(name, "cyttsp5", 7) &&
		    sscanf(g.gl_pathv[i], "/sys/class/input/event%d/", &n) == 1) {
			snprintf(dev, sizeof(dev), "/dev/input/event%d", n);
			fd = open(dev, O_RDONLY | O_CLOEXEC);
		}
		if (f)
			fclose(f);
	}
	globfree(&g);
	return fd;
}

static int slide(const char *what, int seconds)
{
	int n = reports;

	out('T', ">> %s: slide a finger over the cover screen for %d seconds (it stays dark)", what, seconds);
	sleep(seconds);
	return reports - n;
}

int main(int argc, char **argv)
{
	int sensor = argc == 4 && !strcmp(argv[2], "sensor"), cover = argc == 3 && !strcmp(argv[2], "cover");
	int quiet_s = getenv("QUIET") ? atoi(getenv("QUIET")) : 5, slide_s = getenv("SLIDE") ? atoi(getenv("SLIDE")) : 6;
	int fd = -1, n, bad = 0;
	pthread_t th;
	fpc_tee *t;

	if (!sensor && !cover) {
		fprintf(stderr, "usage: oneli-fp-touch TA_DIR sensor STATE_DIR | cover\n");
		return 2;
	}
	setvbuf(stdout, NULL, _IOLBF, 0);
	setenv("ONELI_TEE_ROUTE", "qcomtee", 1);
	fpc_tee_set_log(log_line);
	if (cover) {
		fd = cover_open();
		if (fd < 0) {
			out('S', "cover_touch missing");
			return 1;
		}
		pthread_create(&th, NULL, cover_reader, &fd);
		n = slide("first alone", slide_s);
		out('S', "cover_alone %d reports", n);
		bad |= !n;
	}
	n = irqs();
	if (fpc_tee_open(&t, argv[1], sensor ? argv[3] : NULL, 0)) {
		out('S', "open failed");
		return 1;
	}
	out('S', "open ok, %d interrupts since the driver was loaded, %d before", irqs(), n);
	fpc_tee_set_callback(t, event, NULL);
	if (sensor) {
		out('T', "keep your fingers off the power button for %d seconds", quiet_s);
		n = irqs();
		int r = fpc_tee_wait_finger(t, quiet_s);
		out('S', "quiet %s, %d interrupts", r == 0 ? "ok" : r > 0 ? "touch_without_finger" : "failed", irqs() - n);
		bad |= r != 0;
		bad |= touches(t, 5, 8) != 0;
		out('S', "captures %d good, %d refused, %d missed", good, refused, missed);
		bad |= good < 5;
		n = fpc_tee_db_check(t);
		out('S', "database %s", n == 0 ? "ok, empty one stored and loaded again" : "failed");
		bad |= n != 0;
	} else {
		n = reports;
		out('T', "now keep sliding on the cover with one hand and use the sensor with the other");
		bad |= touches(t, 4, 7) != 0;
		n = reports - n;
		out('S', "captures_with_cover %d good, %d refused, %d missed, %d cover reports meanwhile", good, refused, missed, n);
		bad |= good < 4 || !n;
		n = slide("last time, cover only", slide_s);
		out('S', "cover_after %d reports", n);
		bad |= !n;
	}
	fpc_tee_close(t);
	out('S', "%s %s", sensor ? "sensor_test" : "cover_test", bad ? "FAILED" : "PASS");
	return bad;
}
