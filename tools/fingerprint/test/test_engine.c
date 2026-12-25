// SPDX-License-Identifier: GPL-3.0-or-later
/* The libfprint engine against the stand-in application, on both routes. */
#include "fpc_tee.h"
#include "mock.h"
#include <errno.h>
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>
static int bad;
static char ev[512];
static uint32_t matched;
static void ok(int c, const char *w) { printf("%s %s\n", c ? "ok  " : "FAIL", w); if (!c) { bad++; printf("     seen %s\n     events %s\n", mock.seen, ev); } }
static void quiet(const char *l) { (void)l; }
static void cb(void *u, fpc_event e, int left, uint32_t id)
{ (void)u; (void)left; strncat(ev, fpc_event_name(e), sizeof(ev) - strlen(ev) - 2); strcat(ev, ";"); if (e == FPC_MATCH) matched = id; }
static void fresh(void) { mock.seen[0] = ev[0] = 0; }
static void *stop(void *t) { usleep(200000); fpc_tee_cancel(t); return NULL; }
static void *touch(void *t) { (void)t; usleep(400000); mock_finger(0); usleep(400000); mock_finger(1); return NULL; }
static int saw(const char *s) { return strstr(mock.seen, s) != NULL; }
static void go(const char *route)
{
	fpc_tee *t; uint32_t ids[25], id = 9; char dir[256], db[512]; struct stat st; pthread_t th; int r;

	printf("-- %s\n", route); setenv("ONELI_TEE_ROUTE", route, 1);
	memset(&mock, 0, sizeof(mock)); mock.level = 0;
	snprintf(dir, sizeof(dir), "%s-%s", getenv("STATE"), route);
	fresh(); ok(fpc_tee_open(&t, getenv("TA_DIR"), dir, 1) < 0 && !saw("load"), "file service refused, nothing loaded");
	fresh(); r = fpc_tee_open(&t, getenv("TA_DIR"), dir, 0); ok(!r && saw("12/1;10/0;10/5;"), "open");
	if (r) return;
	fpc_tee_set_callback(t, cb, NULL);
	ok(!stat(dir, &st) && (st.st_mode & 0777) == 0700, "state directory 0700");
	fresh(); ok(fpc_tee_list(t, ids, 25) == 0, "list: empty");
	ok(fpc_tee_db_check(t) == 0, "database: load, store, load again");
	mock.finger = 1;
	fresh(); ok(fpc_tee_identify(t, 2, 1) == 0 && strstr(ev, fpc_event_name(FPC_NO_MATCH)) && !saw("10/3;") && !saw("10/4;"), "nothing enrolled: no match without a touch");
	fresh(); r = fpc_tee_enrol(t, &id, 2);
	ok(r == 1 && !id && strstr(ev, fpc_event_name(FPC_ERROR_AUTH_REQUIRED)), "enrolment refused");
	ok(!saw("10/3;") && !saw("10/4;") && !saw("11/1;") && !saw("11/2;") && !saw("11/3;") && !saw(";3/"), "  before any touch or enrol command");
	fresh(); pthread_create(&th, NULL, touch, NULL); r = fpc_tee_capture(t, 3, 1); pthread_join(th, NULL);
	ok(r == 1 && saw("10/4;") && strstr(ev, fpc_event_name(FPC_WAIT_FINGER_UP)), "a resting finger must lift first, then a capture");
	mock_finger(0); fresh(); r = fpc_tee_capture(t, 1, 1); ok(r == 0, "no finger: timeout");
	/* one finger the stand-in already holds */
	mock.fingers = 1; mock.match = 1; fpc_tee_db_check(t); fpc_tee_close(t);
	ok(!fpc_tee_open(&t, getenv("TA_DIR"), dir, 0), "close and open again"); fpc_tee_set_callback(t, cb, NULL);
	ok(fpc_tee_list(t, ids, 25) == 1 && ids[0] == 101, "list: one finger");
	mock.finger = 1; matched = 0; fresh(); ok(fpc_tee_identify(t, 2, 1) == 0 && matched == 101, "identify: match");
	mock.match = 0; mock_finger(0); fpc_tee_cancel_clear(t); pthread_create(&th, NULL, stop, t);
	fresh(); ok(fpc_tee_identify(t, 5, 1) == -ECANCELED, "cancel while waiting"); pthread_join(th, NULL); fpc_tee_cancel_clear(t);
	pthread_create(&th, NULL, touch, NULL); fresh(); r = fpc_tee_identify(t, 3, 1); pthread_join(th, NULL); ok(!r && strstr(ev, fpc_event_name(FPC_NO_MATCH)), "identify: no match");
	ok(fpc_tee_delete(t, 101) == 0 && fpc_tee_list(t, ids, 25) == 0, "delete");
	fpc_tee_close(t);
	snprintf(db, sizeof(db), "ls -l %s | grep -v total | grep -vE '^(-rw-------|drwx------)'", dir); ok(system(db) != 0, "stored files 0600");
	mock.fail_target = 10; mock.fail_code = 0; fresh(); ok(fpc_tee_open(&t, getenv("TA_DIR"), dir, 0) < 0 && saw("10/0;"), "sensor not recognised: open fails");
	ok(!saw("11/"), "  and nothing follows but sleep");
}
int main(void) { fpc_tee_set_log(getenv("SHOW") ? NULL : quiet); go("qcomtee"); go("qseecom"); return bad != 0; }
