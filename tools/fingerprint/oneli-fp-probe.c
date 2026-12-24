// SPDX-License-Identifier: GPL-3.0-or-later
/*
 * oneli-fp-probe: first contact with the stock FPC trusted application (TA).
 *
 *   oneli-fp-probe ROUTE TA_DIR build-info
 *       load the TA, ask its build info, unload. The sensor stays off.
 *   oneli-fp-probe ROUTE TA_DIR sensor-info [OTP_FILE]
 *       also power the sensor and run the TA's own init, OTP read and sleep.
 * ROUTE is qcomtee or qseecom.
 *
 * Exit: 0 all steps passed, 1 failed, 2 wrong use, 3 build-info only: TrustZone
 * answered "unsupported request" and nothing was loaded. Only 3 allows another route.
 *
 * No finger is read. There is no capture, enrol, match, database, Keymaster,
 * Gatekeeper or RPMB command, and send() refuses everything outside the table.
 * The OTP answer can identify this very part: it is never printed, only
 * written to OTP_FILE (0600) if one is given.
 *
 * Command layout: fpc_build_info.c of yzddmr6/xiaomipad-6pro-mainline
 * @ 24d5ccd89d46 (BSD-2-Clause). GPL because of ta/transport_qcomtee.c.
 */
#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>

#include "ta/transport.h"

#define TA "fpctzapp64"
#define INFO_MAX 0x400u
#define OTP_MAX 512u

struct command {
	const char *name;
	uint32_t target, code;
};

/* The complete set this program can send. */
static const struct command BUILD_INFO = { "build-info", 12, 1 };
static const struct command SENSOR_INIT = { "sensor-init", 10, 0 };
static const struct command SENSOR_OTP = { "sensor-otp", 10, 6 };
static const struct command SENSOR_SLEEP = { "sensor-sleep", 10, 5 };

static struct tp ta;

/* FPC's own error number: small negatives, or packed in bits 20 to 25. */
static int fpc_code(int32_t s)
{
	uint32_t u = (uint32_t)s, module = (u >> 26) & 0x1f, code = (u >> 20) & 0x3f;

	if (!module || module == 0x1f)
		return s;
	return s <= 0 ? -(int)code : (int)code;
}

static void build_info(const uint32_t *w)
{
	const char *text = (const char *)w + 24;

	if (w[5] > INFO_MAX)
		return;
	printf("build_info=");
	for (size_t i = 0; i < strnlen(text, w[5]); i++)
		putchar(text[i] >= 0x20 && text[i] < 0x7f ? text[i] : '.');
	putchar('\n');
}

static int otp(const uint8_t *b, const char *file)
{
	size_t used = 0, last = 0;
	int fd;

	for (size_t i = 0; i < OTP_MAX; i++)
		if (b[8 + i])
			used++, last = i + 1;
	printf("otp_bytes_set=%zu otp_length=%zu (not shown)\n", used, last);
	if (!file)
		return 0;
	fd = open(file, O_WRONLY | O_CREAT | O_EXCL | O_NOFOLLOW | O_CLOEXEC, 0600);
	if (fd < 0 || write(fd, b + 8, last) != (ssize_t)last || close(fd)) {
		perror("otp file");
		return -1;
	}
	return 0;
}

/* 0 = the TA answered status 0. */
static int send_command(const struct command *c, const char *file)
{
	struct tp_buf b = { 0 };
	int32_t status = -1;
	uint32_t *w;
	int r;

	if (!((c->target == 12 && c->code == 1) ||
	      (c->target == 10 && (c->code == 0 || c->code == 5 || c->code == 6))))
		return -1;
	printf("step=%s\n", c->name);
	if (ta.ops->alloc(&ta, 4096, &b)) {
		printf("%s=no-memory\n", c->name);
		return -1;
	}
	w = b.addr;
	w[0] = c->target;
	w[1] = c->code;
	if (c == &BUILD_INFO)
		w[5] = INFO_MAX;
	r = ta.ops->send(&ta, &b, &status);
	if (r)
		printf("%s=not-delivered\n", c->name);
	else
		printf("%s=%d hex=%08x\n", c->name, fpc_code(status), (uint32_t)status);
	if (!r && !status && c == &BUILD_INFO)
		build_info(w);
	if (!r && !status && c == &SENSOR_OTP)
		otp(b.addr, file);
	explicit_bzero(b.addr, b.size);
	ta.ops->release(&ta, &b);
	return r || status ? -1 : 0;
}

int main(int argc, char **argv)
{
	int sensor = argc >= 4 && !strcmp(argv[3], "sensor-info");
	int power = -1, failed;

	if (argc < 4 || argc > 4 + sensor || (!sensor && strcmp(argv[3], "build-info")) ||
	    (strcmp(argv[1], "qcomtee") && strcmp(argv[1], "qseecom"))) {
		fprintf(stderr, "usage: oneli-fp-probe qcomtee|qseecom TA_DIR build-info | sensor-info [OTP_FILE]\n");
		return 2;
	}
	setvbuf(stdout, NULL, _IONBF, 0);
	if (sensor) {
		power = open("/dev/fpc1020", O_RDWR | O_CLOEXEC);
		if (power < 0) {
			perror("/dev/fpc1020");
			return 1;
		}
		printf("sensor=powered\n");
	}
	failed = tp_open(&ta, argv[1], argv[2], TA);
	printf("ta_loaded=%s route=%s\n", failed ? "no" : TA, argv[1]);
	if (!failed) {
		failed = send_command(&BUILD_INFO, NULL);
		if (sensor && !failed) {
			failed = send_command(&SENSOR_INIT, NULL);
			if (!failed)
				failed = send_command(&SENSOR_OTP, argc == 5 ? argv[4] : NULL);
			/* Always put it to sleep before the power goes. */
			failed |= send_command(&SENSOR_SLEEP, NULL);
		}
		tp_close(&ta);
	}
	if (power >= 0)
		close(power);
	if (failed && !sensor && ta.unsupported) {
		printf("result=UNSUPPORTED\n");
		return 3;
	}
	printf("result=%s\n", failed ? "FAIL" : "OK");
	return failed ? 1 : 0;
}
