/* SPDX-License-Identifier: GPL-2.0-only */
/* Synthetic QEMU virt PID1 only. Never package for a handset. */
#define _GNU_SOURCE
#define main unused_round42_main
#include "../../userspace/adapter-status/init.c"
#undef main
#include "n1_consumer.h"
#include <stdio.h>
#include <stdlib.h>
#include <stdarg.h>
#include <inttypes.h>
#include <linux/capability.h>
#include <sys/syscall.h>

static const char *mode;
static int status_fd=-1, reason_fd=-1;
static bool is(const char *s) { return !strcmp(mode,s); }
int __real_uname(struct utsname *);
int __real_openat(int,const char *,int,...);
ssize_t __real_read(int,void *,size_t);

int __wrap_uname(struct utsname *u)
{
    int rc=__real_uname(u);
    if (rc || getpid()==1) return rc;
    dprintf(1,"N1Q RELEASE actual=%s\n",u->release);
    if (is("release-mismatch")) {
        strcpy(u->release,"n1-qemu-mismatched-release");
        dprintf(1,"N1Q FIXTURE release-mismatch\n");
    }
    return rc;
}
int __wrap_openat(int dir,const char *name,int flags,...)
{
    /* All included observation helpers are read-only. */
    if (flags & (O_CREAT|O_WRONLY|O_RDWR)) { errno=EPERM; return -1; }
    bool reason=!strcmp(name,"oneli_fdt_reason"), status=!strcmp(name,"oneli_fdt_status");
    if (getpid()!=1 && reason && is("missing")) {
        dprintf(1,"N1Q FIXTURE missing reason\n"); errno=ENOENT; return -1;
    }
    int fd=__real_openat(dir,name,flags);
    if (getpid()!=1 && fd>=0 && (reason||status)) {
        status_fd=status?fd:-1;
        reason_fd=reason?fd:-1;
    }
    return fd;
}
ssize_t __wrap_read(int fd,void *buf,size_t size)
{
    bool record=getpid()!=1 && (fd==status_fd || fd==reason_fd);
    if (record && fd==reason_fd && is("blocked")) {
        dprintf(1,"N1Q FIXTURE blocked reason\n");
        for (;;) pause();
    }
    ssize_t n=__real_read(fd,buf,size);
    if (record && n>0) {
        unsigned char *p=buf;
        char hex[25];
        if (n>11) { errno=EIO; return -1; }
        for (ssize_t i=0;i<n;++i) snprintf(hex+2*i,3,"%02x",p[i]);
        dprintf(1,"N1Q READ %s hex=%s\n",fd==reason_fd?"reason":"status",hex);
        if (fd==reason_fd && is("inconsistent") && n>=4 &&
            !memcmp(p,"v1 4",4)) {
            p[3]='5';
            dprintf(1,"N1Q FIXTURE inconsistent reason 4->5\n");
        }
    }
    return n;
}

/* Require real QEMU virt root compatibility before ANY restart. The
 * accepted synthetic injection appends moto,oneli to linux,dummy-virt.
 * prepare_sys may be needed after the deliberately rejected release. */
static bool virt_guard(void)
{
    int root=open("/",DIR_FLAGS|O_NOFOLLOW),sys=-1;
    uint64_t id;
    if(root<0)return false;
    enum result prep=prepare_sys(root,&sys,&id);
    close(root);
    if(prep!=SELECTED)return false;
    const char *names[]={"firmware","devicetree","base"};
    int fd=sys;
    for(size_t i=0;i<3;++i){
        int next=openat(fd,names[i],DIR_FLAGS|O_NOFOLLOW);
        close(fd);fd=next;
        if(fd<0)return false;
        if(!verified_sysfs(fd,id)){close(fd);return false;}
    }
    unsigned char b[65];size_t n;
    bool ok=n1_read_record(fd,id,"compatible",b,64,&n);
    close(fd);
    static const char plain[]="linux,dummy-virt";
    static const char injected[]="linux,dummy-virt\0moto,oneli";
    return ok && ((n==sizeof(plain)&&!memcmp(b,plain,n)) ||
                  (n==sizeof(injected)&&!memcmp(b,injected,n)));
}

static bool cap_boot(bool enable)
{
    struct __user_cap_header_struct h={.version=_LINUX_CAPABILITY_VERSION_3,.pid=0};
    struct __user_cap_data_struct d[2]={{0}};
    if(syscall(SYS_capget,&h,d))return false;
    const unsigned word=CAP_SYS_BOOT/32, bit=1U<<(CAP_SYS_BOOT%32);
    if(!(d[word].permitted&bit))return false;
    if(enable)d[word].effective|=bit;
    else d[word].effective&=~bit;
    if(syscall(SYS_capset,&h,d))return false;
    if(syscall(SYS_capget,&h,d))return false;
    return !!(d[word].effective&bit)==enable;
}
static _Noreturn void fail(const char *why)
{
    dprintf(1,"N1Q FAIL %s\n",why);
    resident_hold();
}
int main(void)
{
    if(getpid()!=1)return 2;
    (void)n1_host_slot; /* Host decoder remains in the unchanged included source. */
    int64_t start=now_ms();
    mode=getenv("N1_QEMU_CASE");
    if(!mode || !(is("identity")||is("ddr")||is("mem")||is("missing")||
       is("inconsistent")||is("release-mismatch")||is("blocked")||
       is("restart-fail")))fail("emulator case required");
    if(start<0)fail("clock");
    dprintf(1,"N1Q BEGIN case=%s start_ms=%" PRId64 "\n",mode,start);
    enum result r=collect(start+OBSERVE_MS,n1_observe);
    int64_t done=now_ms();
    if(done<start||done-start>=OBSERVE_MS)r=OBS_TIMEOUT;
    int64_t deadline=n1_deadline(start,done,r);
    if(deadline<0)fail("deadline");
    dprintf(1,"N1Q PLAN slot=%u delay_ms=%" PRId64 " observed_ms=%" PRId64 " report=%d\n",
            n1_slot(r),deadline-start,done-start,(int)r);
    if(!virt_guard())fail("not synthetic QEMU virt");
    dprintf(1,"N1Q VIRT_GUARD PASS\n");
    /* Only the missing-record case exercises the entire selected delay.
     * Positive cases observe the unscaled absolute deadline, then invoke
     * restart early as an explicitly labelled emulator-only test. */
    if(is("missing")){
        if(!until_ms(deadline))fail("absolute sleep");
        int64_t elapsed=now_ms()-start;
        if(elapsed<deadline-start)fail("early wake");
        dprintf(1,"N1Q ELAPSED full_deadline_ms=%" PRId64 "\n",elapsed);
    }else dprintf(1,"N1Q DEADLINE_ONLY no_full_wait\n");
    if(is("restart-fail")&&!cap_boot(false))fail("drop CAP_SYS_BOOT");
    dprintf(1,"N1Q RESTART_REQUEST attempt=1\n");
    errno=0;
    int rc=reboot(RB_AUTOBOOT);
    int err=errno;
    dprintf(1,"N1Q RESTART_RETURN attempt=1 rc=%d errno=%d\n",rc,err);
    if(!is("restart-fail")||rc!=-1||err!=EPERM)fail("unexpected restart return");
    int64_t retry_start=now_ms();
    if(!wait_seconds(RETRY_SECONDS))fail("retry sleep");
    int64_t retry_elapsed=now_ms()-retry_start;
    if(retry_elapsed<RETRY_SECONDS*1000)fail("short retry");
    dprintf(1,"N1Q RETRY_ELAPSED ms=%" PRId64 "\n",retry_elapsed);
    dprintf(1,"N1Q RESTART_REQUEST attempt=2\n");
    errno=0;rc=reboot(RB_AUTOBOOT);err=errno;
    dprintf(1,"N1Q RESTART_RETURN attempt=2 rc=%d errno=%d\n",rc,err);
    if(rc!=-1||err!=EPERM)fail("unexpected retry return");
    /* Verify terminal hold decision. Test-only cleanup restores the effective
     * capability and powers off; no third restart attempt or phone policy. */
    dprintf(1,"N1Q HOLD_DECISION test_only_poweroff\n");
    if(!cap_boot(true))fail("restore CAP_SYS_BOOT");
    reboot(RB_POWER_OFF);
    fail("cleanup returned");
}
