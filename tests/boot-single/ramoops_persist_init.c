// SPDX-License-Identifier: GPL-2.0-or-later
/* QEMU virt only; intentionally exits PID1 to exercise the panic writer.
 * Never included in an Oneli ramdisk. */
#include <dirent.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mount.h>
#include <sys/reboot.h>
#include <unistd.h>

static char buf[262145];
static const char marker[]="ONELI_QEMU_RAMOOPS_FIRST_BOOT_ONLY";
static int contains(const char *path,const char *token)
{
	int fd=open(path,O_RDONLY);
	if (fd<0)return 0;
	ssize_t n=read(fd,buf,sizeof(buf)-1);
	close(fd);
	if (n<0)return 0;
	buf[n]=0;
	return strstr(buf,token)!=NULL;
}
int main(void)
{
	if(mount("sysfs","/sys","sysfs",0,NULL) ||
	   !contains("/sys/module/pstore/parameters/backend","ramoops") ||
	   mount("pstore","/pstore","pstore",MS_RDONLY,NULL))goto fail;
	DIR *d=opendir("/pstore");
	if(!d)goto fail;
	struct dirent *e;
	int console=0,panic=0;
	while((e=readdir(d))){
		char p[512];
		if(snprintf(p,sizeof(p),"/pstore/%s",e->d_name)>=(int)sizeof(p))goto fail;
		if(!strncmp(e->d_name,"console-ramoops-",16) && contains(p,marker))console=1;
		if(!strncmp(e->d_name,"dmesg-ramoops-",14) && contains(p,"Attempted to kill init"))panic=1;
	}
	closedir(d);
	if(console || panic){
		printf("RAMOOPS_QEMU_SECOND console=%d panic=%d\n",console,panic);
		fflush(stdout);
		reboot(RB_POWER_OFF);
		goto fail;
	}
	int fd=open("/dev/kmsg",O_WRONLY);
	if(fd<0 || write(fd,marker,sizeof(marker)-1)!=(ssize_t)(sizeof(marker)-1))goto fail;
	close(fd);
	puts("RAMOOPS_QEMU_FIRST");
	fflush(stdout);
	return 42;
fail:
	puts("RAMOOPS_QEMU_FAIL");
	fflush(stdout);
	reboot(RB_POWER_OFF);
	return 1;
}
