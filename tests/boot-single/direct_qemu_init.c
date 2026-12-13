// SPDX-License-Identifier: GPL-2.0-or-later
/* QEMU only: observe late FDT identity and the post-activation PID1 boundary. */
#include <stdint.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <sys/mount.h>
#include <sys/reboot.h>
static void fail(const char *s)
{
	printf("DQ PID1 FAIL %s\n",s);
	fflush(stdout);
	for (;;) pause();
}
int main(void)
{
	unsigned char buf[4096];
	uint64_t hash=UINT64_C(14695981039346656037);
	size_t total=0,n;
	FILE *f;
	if (getpid()!=1) fail("pid");
	if (mount("sysfs","/sys","sysfs",0,NULL)) fail("sysfs");
	f=fopen("/sys/firmware/fdt","rb");
	if (!f) fail("fdt");
	while ((n=fread(buf,1,sizeof(buf),f))) {
		if (total+n>2*1024*1024) fail("fdt-size");
		total+=n;
		for (size_t i=0;i<n;i++) hash=(hash^buf[i])*UINT64_C(1099511628211);
	}
	if (ferror(f)||fclose(f)||total<40) fail("fdt-read");
	printf("DQ PID1 PASS bytes=%zu hash=%016" PRIx64 "\n",total,hash);
	fflush(stdout);
	sync();
	reboot(RB_POWER_OFF);
	fail("poweroff");
}
