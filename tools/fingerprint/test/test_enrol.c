// SPDX-License-Identifier: GPL-3.0-or-later
/* oneli-fp-enrol against the stand-ins: what is sent, and that check never writes. */
#include "mock.h"
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
int enrol_main(int, char **);
static void *finger(void *u) { for (;;) { usleep(300000); mock_finger(1); usleep(150000); mock_finger(0); } return u; }
int main(int c, char **v)
{
	char *a[] = { "e", getenv("TA_DIR"), v[1], getenv("STATE"), NULL }; pthread_t t; int r, g = 0;
	(void)c; mock.match = strcmp(v[2], "nomatch") != 0; if (!strcmp(v[2], "saved")) mock.fingers = mock.sticky = 1;
	if (!strcmp(v[2], "oldkm")) mock.km_version = 500;
	if (!strcmp(v[2], "gkno")) mock.km_refuse = 0x21001;
	if (!strcmp(v[2], "nokey")) mock.km_refuse = 0x205;
	pthread_create(&t, NULL, finger, NULL); r = enrol_main(!strcmp(v[1], "check") ? 3 : 4, a);
	for (char *p = mock.seen; (p = strstr(p, "km21001;")); p++) g++;
	printf("exit %d, identities made %d, writes while checking %s\n", r, g, strcmp(v[1], "check") || !strstr(mock.seen, "km21") ? "none" : "FOUND"); if (getenv("SHOW")) puts(mock.seen);
	fflush(stdout); _exit(0);
}
