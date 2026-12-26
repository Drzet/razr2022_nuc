// SPDX-License-Identifier: GPL-3.0-or-later
/* oneli-fp-touch with a stand-in finger and a stand-in cover (a pipe full of reports). */
#include "mock.h"
#include <linux/input.h>
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
int touch_main(int, char **);
static int cover_works, w;
static void *hand(void *u) { struct input_event e = { .type = EV_SYN, .code = SYN_REPORT }; (void)u;
	for (;;) { usleep(20000); if (cover_works && write(w, &e, sizeof(e)) < 0) return NULL; } return NULL; }
static void *finger(void *u) { (void)u; usleep(1500000); for (;;) { mock_finger(1); usleep(300000); mock_finger(0); usleep(700000); } return NULL; }
int main(int c, char **v)
{
	char *a[] = { "t", getenv("TA_DIR"), v[1], getenv("STATE"), NULL }; int p[2]; char ev[32]; pthread_t t;
	(void)c; setenv("QUIET", "1", 1); setenv("SLIDE", "1", 1); if (pipe(p)) return 9; w = p[1]; snprintf(ev, sizeof(ev), "/proc/self/fd/%d", p[0]); setenv("COVER_EVENT", ev, 1);
	cover_works = !strstr(v[2], "deadcover"); if (strstr(v[2], "ghost")) mock.finger = 1; if (strstr(v[2], "weak")) mock.capture = 7;
	pthread_create(&t, NULL, hand, NULL); if (!strstr(v[2], "nofinger")) pthread_create(&t, NULL, finger, NULL);
	int r = touch_main(!strcmp(v[1], "cover") ? 3 : 4, a);
	printf("exit %d%s\n", r, strstr(mock.seen, "11/1;") || strstr(mock.seen, "11/2;") || strstr(mock.seen, "3/2;11") || strstr(mock.seen, "11/4;") ? " ENROL OR MATCH" : "");
	fflush(stdout); _exit(0);
}
