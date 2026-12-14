// SPDX-License-Identifier: GPL-2.0-or-later
/* Synthetic QEMU PID1 only. Never a phone ramdisk. */
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mount.h>
#include <sys/reboot.h>
#include <unistd.h>

static int read_record(const char *name, char out[64])
{
	int fd=open(name,O_RDONLY|O_NOFOLLOW);
	if (fd<0) return -1;
	ssize_t n=read(fd,out,63);
	char extra;
	ssize_t eof=read(fd,&extra,1);
	close(fd);
	if (n<=0 || n>=63 || eof!=0 || out[n-1]!='\n')
		return -1;
	out[n]=0;
	return 0;
}
int main(void)
{
	char status[64], reason[64], expected[64];
	unsigned s,v,ss,vv,r;
	if (mount("sysfs","/sys","sysfs",0,NULL) ||
	    read_record("/sys/firmware/oneli_fdt_status",status) ||
	    read_record("/sys/firmware/oneli_fdt_reason",reason))
		goto fail;
	if (sscanf(status,"v1 %u %u",&s,&v)!=2 ||
	    sscanf(reason,"v1 %u %u %u",&ss,&vv,&r)!=3 ||
	    s!=ss || v!=vv || s>12 || v>1 || r>13 ||
	    ((s==9)!=(r!=0)))
		goto fail;
	snprintf(expected,sizeof(expected),"v1 %u %u\n",s,v);
	if (strcmp(status,expected))goto fail;
	snprintf(expected,sizeof(expected),"v1 %u %u %u\n",ss,vv,r);
	if (strcmp(reason,expected))goto fail;
	/* No pstore filesystem or RAM backend in this build. */
	if (!mount("pstore","/pstore","pstore",0,NULL))goto fail;
	if (errno!=ENODEV)goto fail;
	if (!access("/sys/module/ramoops",F_OK) || errno!=ENOENT)goto fail;
	printf("N1 PID1 status=%u valid=%u reason=%u pstore=unavailable\n",s,v,r);
	fflush(stdout);
	sync();
	reboot(RB_POWER_OFF);
fail:
	puts("N1 PID1 FAIL");
	fflush(stdout);
	sync();
	reboot(RB_POWER_OFF);
	return 1;
}
