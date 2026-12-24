// SPDX-License-Identifier: GPL-3.0-or-later
/* The exact commands of the contact program on both routes. */
#include "mock.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>
int probe_main(int, char **);
static int bad;
static void run(const char *what, const char *want, int code, const char *route, const char *mode, const char *otp)
{
	char *a[] = { "p", (char *)route, getenv("TA_DIR"), (char *)mode, (char *)otp, 0 };
	int out, r;
	fflush(stdout); out = dup(1); if (!freopen("/dev/null", "w", stdout)) exit(1);
	mock.seen[0] = 0; mock.sensor_on = 0;
	r = probe_main(otp ? 5 : 4, a);
	fflush(stdout); dup2(out, 1); close(out);
	stdout = fdopen(dup(1), "w");
	if (r != code || strcmp(mock.seen, want)) { bad++; printf("FAIL %s: %d %s\n  want %d %s\n", what, r, mock.seen, code, want); } else printf("ok   %s\n", what);
	fflush(stdout);
}
int main(void)
{
	if (getenv("STEP")) { int env = *getenv("STEP") == 'e', r = atoi(getenv("RES")), want = r == 2 ? 3 : 1; if (env) mock.env_result = r; else mock.open_result = r;
		run(env ? "client environment, first contact" : "loader service, first contact", "", want, "qcomtee", "build-info", 0); return bad != 0; }
	char otp[] = "/tmp/otpXXXXXX"; struct stat st;
	close(mkstemp(otp)); unlink(otp);
	mock.no_qcomtee = 1; run("no device node", "", 1, "qcomtee", "build-info", 0); mock.no_qcomtee = 0;
	run("qcomtee, application only", "load-qcomtee:192;12/1;unload;", 0, "qcomtee", "build-info", 0);
	run("qcomtee, sensor", "power;load-qcomtee:192;12/1;10/0;10/6;10/5;unload;", 0, "qcomtee", "sensor-info", otp);
	if (stat(otp, &st) || st.st_size != 40 || (st.st_mode & 0777) != 0600) { bad++; puts("FAIL otp file"); } else puts("ok   otp file 40 bytes, 0600");
	unlink(otp);
	run("qseecom, application only", "load-qseecom;12/1;", 0, "qseecom", "build-info", 0);
	run("qseecom, sensor", "power;load-qseecom;12/1;10/0;10/6;10/5;", 0, "qseecom", "sensor-info", 0);
	mock.fail_target = 10; run("sleep also after a failed init", "power;load-qcomtee:192;12/1;10/0;10/5;unload;", 1, "qcomtee", "sensor-info", 0);
	mock.fail_target = 12; mock.fail_code = 1; run("no sensor command if the application fails", "power;load-qcomtee:192;12/1;unload;", 1, "qcomtee", "sensor-info", 0);
	mock.fail_target = 0;
	mock.load_result = 2; run("unsupported request: exit 3", "load-qcomtee:192;", 3, "qcomtee", "build-info", 0);
	run("never exit 3 with the sensor on", "power;load-qcomtee:192;", 1, "qcomtee", "sensor-info", 0);
	mock.load_ret = -1; run("not delivered: exit 1 whatever the result says", "load-qcomtee:192;", 1, "qcomtee", "build-info", 0); mock.load_ret = 0;
	mock.load_result = 1; run("non-specific error: exit 1", "load-qcomtee:192;", 1, "qcomtee", "build-info", 0);
	mock.load_result = -96; run("transport error: exit 1", "load-qcomtee:192;", 1, "qcomtee", "build-info", 0); mock.load_result = 0;
	mock.lookup_ret = -1; run("lookup not delivered: nothing loaded, exit 1", "", 1, "qcomtee", "build-info", 0); mock.lookup_ret = 0;
	mock.no_ta = 1; run("application refused", "load-qcomtee:192;", 1, "qcomtee", "build-info", 0); mock.no_ta = 0;
	mock.no_sensor = 1; run("no sensor node: nothing loaded", "", 1, "qcomtee", "sensor-info", 0);
	run("unknown mode refused", "", 2, "qcomtee", "enrol", 0); run("unknown route refused", "", 2, "auto", "build-info", 0);
	return bad != 0;
}
