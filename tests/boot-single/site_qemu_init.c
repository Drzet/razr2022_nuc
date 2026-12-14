// SPDX-License-Identifier: GPL-2.0-or-later
/* Synthetic QEMU PID1 only. Never a phone ramdisk. */
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <stdbool.h>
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
	char status[64], reason[64], site[64], expected[64];
	unsigned s,v,ss,vv,r,fs,fv,f;
	if (mount("sysfs","/sys","sysfs",0,NULL) ||
	    read_record("/sys/firmware/oneli_fdt_status",status) ||
	    read_record("/sys/firmware/oneli_fdt_reason",reason) ||
	    read_record("/sys/firmware/oneli_fdt_site",site))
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
	if (sscanf(site,"v1 %u %u %u",&fs,&fv,&f)!=3 ||
	    fs!=s || fv!=v || f>14 || ((s==6 && v==1)!=(f!=0)))goto fail;
	snprintf(expected,sizeof(expected),"v1 %u %u %u\n",fs,fv,f);
	if (strcmp(site,expected))goto fail;
	/* The generic core is retained for ACPI APEI; this DT-only test
	 * must have no registered backend and no records. */
	char backend[64];
	if (read_record("/sys/module/pstore/parameters/backend",backend) ||
	    (strcmp(backend,"(null)\n") && strcmp(backend,"\n")))goto fail;
	if (mount("pstore","/pstore","pstore",MS_RDONLY,NULL))goto fail;
	DIR *dir=opendir("/pstore");
	if (!dir)goto fail;
	struct dirent *entry;
	bool empty=true;
	errno=0;
	while ((entry=readdir(dir)))
		if (strcmp(entry->d_name,".") && strcmp(entry->d_name,".."))
			empty=false;
	if (errno)empty=false;
	closedir(dir);
	if (!empty || !access("/sys/module/ramoops",F_OK) || errno!=ENOENT)goto fail;
	printf("N1 PID1 status=%u valid=%u reason=%u site=%u pstore=unavailable\n",s,v,r,f);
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
