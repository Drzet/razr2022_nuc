// SPDX-License-Identifier: GPL-3.0-or-later
/* The second image during one touch: when it is taken, when not, and that it is only one. */
#include "fpc_tee.h"
#include "mock.h"
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
static int bad, hits, misses;
static fpc_tee *t;
static void quiet(const char *l) { (void)l; }
static void cb(void *u, fpc_event e, int left, uint32_t id) { (void)u; (void)left; (void)id; hits += e == FPC_MATCH; misses += e == FPC_NO_MATCH; }
static int count(const char *s) { int n = 0; for (char *p = mock.seen; (p = strstr(p, s)); p++) n++; return n; }
static void *tap(void *u) { mock_finger(0); usleep(250000); mock_finger(1); return u; }
static void look(const char *w, int from, int nomatch, int lifted, int hit, int images, int asked, int ended, int stores)
{
	pthread_t th; int r, c;

	mock.match = from; mock.looks = mock.stores = 0; mock.nomatch = nomatch; hits = misses = 0; mock.seen[0] = 0; mock.lift = lifted;
	pthread_create(&th, NULL, tap, NULL); r = fpc_tee_identify(t, 3, 1); pthread_join(th, NULL);
	c = !r && hits == hit && misses == !hit && count("10/4;") == images && count("11/4;") == asked && count("11/5;") == ended && mock.stores == stores;
	printf("%s %s\n", c ? "ok  " : "FAIL", w); if (!c) { bad++; printf("     %d hits %d misses %d, %d stores, seen %s\n", r, hits, misses, mock.stores, mock.seen); }
}
int main(void)
{
	fpc_tee_set_log(getenv("SHOW") ? NULL : quiet); setenv("ONELI_TEE_ROUTE", "qcomtee", 1); mock.fingers = mock.sticky = 1;
	if (fpc_tee_open(&t, getenv("TA_DIR"), getenv("STATE"), 0)) return 1;
	fpc_tee_set_callback(t, cb, NULL);
	look("first image matches: no second one", 1, 0, 0, 1, 1, 1, 1, 0);
	look("second image matches", 2, 4, 0, 1, 2, 2, 1, 0);
	look("second image matches, first session ended by us", 2, 0, 0, 1, 2, 2, 2, 0);
	look("neither matches: one answer, never a third image", 0, 4, 0, 0, 2, 2, 0, 0);
	look("neither matches, sessions left open", 0, 0, 0, 0, 2, 2, 2, 0);
	look("finger already lifted: no second image", 2, 4, 1, 0, 1, 1, 0, 0);
	mock.updated = 1;	/* as Oneli's TA, seen on 24 December */
	look("changed template: a match is stored", 1, 0, 0, 1, 1, 1, 1, 1);
	look("changed template: second image still taken, only the match is stored", 2, 0, 0, 1, 2, 2, 2, 1);
	look("changed template: a stranger's touch is never stored", 0, 0, 0, 0, 2, 2, 2, 0);
	mock.updated = 0;
	mock.lift = 0; mock.fail_target = 11; mock.fail_code = 4; mock.seen[0] = 0; hits = misses = 0; mock_finger(1);
	{ pthread_t th; int r; pthread_create(&th, NULL, tap, NULL); r = fpc_tee_identify(t, 3, 1); pthread_join(th, NULL); int c = r < 0 && !hits && count("11/4;") == 1; printf("%s an error of the TA is not tried again\n", c ? "ok  " : "FAIL"); bad += !c; }
	return bad != 0;
}
