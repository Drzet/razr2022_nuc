/* SPDX-License-Identifier: GPL-2.0-only */
/* Compile the production source in this TU to test its private functions.
 * Link-wrap all destructive calls; real directories are disposable fixtures. */
#define main diag_main
#include "../../userspace/adapter-status/init.c"
#undef main
#include <assert.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <ftw.h>

static char root_path[512];
static bool mounted, writable, foreign, nonram, bad_id, bad_post_mount, bad_class, read_error, property_error, chunk_read, block_read;
static bool mount_fail, fake_time, fake_ipc, bad_clock, bad_sleep, retry_fail;
static bool uname_fail, unterminated, pipe_fail, fork_fail, poll_fail, read_fail, expire;
static const char *release = EXPECTED_RELEASE;
static int mock_pid = 1, mount_calls, opens, queries, sample_reads, interrupts, retry_interrupts;
static int reboots, returning_reboots, retries, kills, waits, pipe_calls;
static int64_t tick, reboot_at[2], fake_finish = 5500;
static enum result reported = SELECTED;
static pid_t real_child;
static int notify_fd=-1;
static unsigned cases;
static int terminal;
#include <setjmp.h>
static jmp_buf finish;

static void fd_path(int fd, char path[1024])
{
    char p[64], buf[1024];
    snprintf(p, sizeof(p), "/proc/self/fd/%d", fd);
    ssize_t n = readlink(p, buf, sizeof(buf) - 1);
    assert(n >= 0 && n < 1023); buf[n] = 0; strcpy(path, buf);
    assert(!strncmp(path, root_path, strlen(root_path)));
}
static bool sys_path(const char *p)
{
    return !strncmp(p + strlen(root_path), "/sys", 4);
}
static void path(char out[1024], const char *suffix)
{
    assert(snprintf(out, 1024, "%s%s", root_path, suffix) < 1024);
}
static void mk(const char *suffix)
{
    char p[1024]; path(p, suffix); assert(mkdir(p, 0700) == 0);
}
static void rm(const char *suffix, bool dir)
{
    char p[1024]; path(p, suffix); assert((dir ? rmdir(p) : unlink(p)) == 0);
}
static void link_at(const char *suffix, const char *target)
{
    char p[1024]; path(p, suffix); assert(symlink(target, p) == 0);
}
#define FW "/sys/firmware"
#define STATUS FW "/oneli_fdt_status"
static void status_bytes(const void *data,size_t n)
{
    char p[1024];path(p,STATUS);
    FILE *f=fopen(p,"wb");assert(f);assert(fwrite(data,1,n,f)==n);assert(!fclose(f));
}
#define LINE(value) status_bytes(value,sizeof(value)-1)
static void class_tree(void){mk(FW);}
static int clear_cb(const char *p,const struct stat *st,int type,struct FTW *ftw)
{(void)st;(void)type;(void)ftw;return remove(p);}
static void clear_tree(void){assert(nftw(root_path,clear_cb,32,FTW_DEPTH|FTW_PHYS)==0);}
static void reset(void)
{
    mounted=writable=foreign=nonram=bad_id=bad_post_mount=bad_class=read_error=property_error=chunk_read=block_read=false;
    mount_fail=fake_time=fake_ipc=bad_clock=bad_sleep=retry_fail=false;
    uname_fail=unterminated=pipe_fail=fork_fail=poll_fail=read_fail=expire=false;
    release=EXPECTED_RELEASE; mock_pid=1; mount_calls=opens=queries=sample_reads=interrupts=retry_interrupts=0;
    reboots=returning_reboots=retries=kills=waits=pipe_calls=0;
    tick=1000; fake_finish=5500; reported=SELECTED; real_child=-1; terminal=0;
}
static void setup(bool ready)
{
    reset(); strcpy(root_path,"/tmp/adapter-test-XXXXXX"); assert(mkdtemp(root_path));
    mk("/sys"); mounted=ready; if(ready) class_tree();
}
static void pass(const char *name) { ++cases; printf("PASS %s\n",name); }

int __real_open(const char *, int, ...);
int __wrap_open(const char *p, int flags, ...)
{
    assert(!(flags & (O_CREAT | O_WRONLY | O_RDWR)));
    if (!strcmp(p,"/")) { ++opens; p=root_path; }
    return __real_open(p,flags);
}
int __wrap_fstatfs(int fd, struct statfs *fs)
{
    char p[1024]; fd_path(fd,p); memset(fs,0,sizeof(*fs));
    fs->f_type = nonram ? EXT4_SUPER_MAGIC : RAMFS_MAGIC;
    if (sys_path(p) && mounted && !bad_post_mount) {
        fs->f_type=SYSFS_MAGIC; fs->f_flags=writable ? 0 : ST_RDONLY;
        if (bad_class && strstr(p,FW)) fs->f_type=TMPFS_MAGIC;
    }
    return 0;
}
int __wrap_statx(int fd, const char *p, int flags, unsigned mask, struct statx *sx)
{
    assert(!*p && (flags & AT_EMPTY_PATH) && mask == STATX_MNT_ID);
    char name[1024]; fd_path(fd,name); memset(sx,0,sizeof(*sx));
    if (!bad_id) sx->stx_mask=STATX_MNT_ID;
    sx->stx_mnt_id=sys_path(name) && (mounted || foreign) ? 2 : 1;
    return 0;
}
int __wrap_mount(const char *source,const char *target,const char *type,unsigned long flags,const void *data)
{
    ++mount_calls;
    assert(!strcmp(source,"sysfs")&&!strcmp(target,"/sys")&&!strcmp(type,"sysfs")&&!data);
    assert(flags==(MS_RDONLY|MS_NOSUID|MS_NODEV|MS_NOEXEC));
    if(mount_fail){errno=EPERM;return -1;}
    mounted=true; class_tree(); return 0;
}
struct dirent *__real_readdir(DIR *);
struct dirent *__wrap_readdir(DIR *d)
{
    char p[1024]; fd_path(dirfd(d),p);
    if (read_error && strstr(p,"/bus/platform/devices") && sample_reads++ >= 3) {errno=EIO;return NULL;}
    return __real_readdir(d);
}
int __wrap_uname(struct utsname *u)
{
    ++queries; memset(u,0,sizeof(*u));
    if(unterminated) memset(u->release,'x',sizeof(u->release)); else {assert(strlen(release)<sizeof(u->release));strcpy(u->release,release);}
    return uname_fail ? -1 : 0;
}
pid_t __wrap_getpid(void) { return mock_pid; }
int __real_clock_gettime(clockid_t,struct timespec*);
int __wrap_clock_gettime(clockid_t id,struct timespec *t)
{
    if(!fake_time)return __real_clock_gettime(id,t);
    assert(id==CLOCK_MONOTONIC); if(bad_clock)return -1;
    t->tv_sec=tick/1000;t->tv_nsec=(tick%1000)*1000000;return 0;
}
int __wrap_clock_nanosleep(clockid_t id,int flags,const struct timespec *t,struct timespec *r)
{
    assert(fake_time && id==CLOCK_MONOTONIC && flags==TIMER_ABSTIME && !r);
    if(bad_sleep)return EINVAL;
    if(interrupts>0){--interrupts;return EINTR;}
    int64_t end=(int64_t)t->tv_sec*1000+t->tv_nsec/1000000;
    if(end>tick)tick=end;
    return 0;
}
int __wrap_nanosleep(const struct timespec *t,struct timespec *r)
{
    assert(fake_time);++retries;
    if(retry_fail){errno=EINVAL;return -1;}
    if(retry_interrupts>0){--retry_interrupts;assert(t->tv_sec==15);*r=(struct timespec){.tv_sec=7,.tv_nsec=500000000};tick+=7500;errno=EINTR;return -1;}
    tick+=(int64_t)t->tv_sec*1000+t->tv_nsec/1000000;return 0;
}
int __wrap_reboot(int cmd)
{
    assert(cmd==RB_AUTOBOOT && reboots<2);reboot_at[reboots++]=tick;
    if(reboots>returning_reboots)longjmp(finish,1);
    errno=EPERM;return -1;
}
int __wrap_pause(void){longjmp(finish,2);}
int __real_pipe2(int[2],int);
int __wrap_pipe2(int f[2],int flags){++pipe_calls;assert(flags==(O_NONBLOCK|O_CLOEXEC));if(pipe_fail){errno=EMFILE;return -1;}return __real_pipe2(f,flags);}
pid_t __real_fork(void);
pid_t __wrap_fork(void){if(fork_fail){errno=EAGAIN;return -1;}if(fake_ipc)return 12345;pid_t p=__real_fork();if(p>0)real_child=p;return p;}
int __real_poll(struct pollfd*,nfds_t,int);
int __wrap_poll(struct pollfd *p,nfds_t n,int ms)
{
    if(!fake_ipc)return __real_poll(p,n,ms);
    assert(n==1 && ms>0 && ms<=10000);
    if(poll_fail){errno=EIO;return -1;}
    if(expire){tick+=ms;return 0;}
    tick+=fake_finish;p->revents=POLLIN;return 1;
}
ssize_t __real_read(int,void*,size_t);
ssize_t __wrap_read(int fd,void *buf,size_t len)
{
    if(!fake_ipc){
        if(property_error||chunk_read||block_read){
            char p[1024];fd_path(fd,p);
            if(strstr(p,STATUS)){
                if(block_read){unsigned char marker=1;assert(notify_fd>=0 && write(notify_fd,&marker,1)==1);for(;;)(void)sleep(60);}
                if(property_error && sample_reads++>=1){errno=EIO;return -1;}
                if(chunk_read && len>1)len=1;
            }
        }
        return __real_read(fd,buf,len);
    }
    assert(len==1);if(read_fail){errno=EIO;return -1;}*(unsigned char*)buf=reported;return 1;
}
/* Fortified libc may route these calls through checked aliases. Keep the
 * same mock behavior while checking the supplied object size. */
int __wrap___poll_chk(struct pollfd *p,nfds_t n,int ms,size_t size)
{
    assert(n<=size/sizeof(*p));return __wrap_poll(p,n,ms);
}
ssize_t __wrap___read_chk(int fd,void *buf,size_t len,size_t size)
{
    assert(len<=size);return __wrap_read(fd,buf,len);
}
int __real_kill(pid_t,int);
int __wrap_kill(pid_t p,int sig){++kills;assert(sig==SIGKILL);if(fake_ipc){assert(p==12345);return 0;}return __real_kill(p,sig);}
pid_t __real_waitpid(pid_t,int*,int);
pid_t __wrap_waitpid(pid_t p,int *s,int opts){++waits;assert(opts==WNOHANG);if(fake_ipc)return 0;return __real_waitpid(p,s,opts);}

static void prep_case(const char *name,enum result expected,int count)
{
    int root=__real_open(root_path,DIR_FLAGS),fd=-1;uint64_t id=0;assert(root>=0);
    assert(prepare_sys(root,&fd,&id)==expected);assert(mount_calls==count);
    if(expected==SELECTED){assert(fd>=0&&id==2);close(fd);}close(root);clear_tree();pass(name);
}
static void live_case(const char *name,enum result expected)
{
    fake_time=true;enum result r=observe();if(r!=expected)fprintf(stderr,"%s expected %d got %d\n",name,expected,r);
    assert(r==expected);clear_tree();pass(name);
}
static void main_case(const char *name,int expected_terminal,int count,int first,int second)
{
    fake_time=fake_ipc=true;
    switch(setjmp(finish)){
    case 0:assert(diag_main()==2);terminal=3;break;
    case 1:terminal=1;break;
    case 2:terminal=2;break;
    default:assert(0);
    }
    assert(terminal==expected_terminal&&reboots==count);
    if(count)assert(reboot_at[0]==1000+first*1000);
    if(count==2)assert(reboot_at[1]==1000+second*1000);
    assert(kills==waits);pass(name);
}
static enum result blocked(void){for(;;) (void)sleep(60); return OBS_TIMEOUT;}
static enum result instant(void){return SELECTED;}
static void ipc_case(const char *name,enum result (*worker)(void),enum result expected,int ms)
{
    reset();int64_t start=now_ms();assert(start>=0);
    assert(collect(start+ms,worker)==expected);
    assert(now_ms()-start<2000&&kills==1&&waits==1&&real_child>0);
    int status;pid_t r=__real_waitpid(real_child,&status,0);assert(r==real_child||(r==-1&&errno==ECHILD));pass(name);
}

int main(void)
{
    setup(true);prep_case("existing-readonly-sysfs",SELECTED,0);
    setup(false);prep_case("fresh-ram-placeholder-mount",SELECTED,1);
    setup(true);writable=true;prep_case("existing-writable-sysfs-rejected",SYS_VERIFY_FAILED,0);
    setup(false);foreign=true;prep_case("foreign-mount-rejected",SYS_UNSAFE,0);
    setup(false);nonram=true;prep_case("nonram-root-rejected",SYS_UNSAFE,0);
    setup(false);bad_id=true;prep_case("unknown-mount-id-rejected",SYS_UNSAFE,0);
    setup(false);rm("/sys",true);link_at("/sys",".");prep_case("symlink-mountpoint-rejected",SYS_UNSAFE,0);
    setup(false);rm("/sys",true);prep_case("missing-mountpoint",SYS_UNSAFE,0);
    setup(false);link_at("/sys/placeholder",".");prep_case("nonempty-placeholder-rejected",SYS_UNSAFE,0);
    setup(false);mount_fail=true;prep_case("mount-failure",SYS_MOUNT_FAILED,1);
    setup(false);bad_post_mount=true;prep_case("postmount-verification-failure",SYS_VERIFY_FAILED,1);

    static const enum result expected[2][13]={
        {UNRUN,BAD_COMBINATION,BOUNDS_INVALID,MALFORMED_INVALID,
         BAD_COMBINATION,BAD_COMBINATION,BAD_COMBINATION,BAD_COMBINATION,
         BAD_COMBINATION,BAD_COMBINATION,BAD_COMBINATION,BAD_COMBINATION,BAD_COMBINATION},
        {BAD_COMBINATION,SELECTED,REJECT_VALID_2,REJECT_VALID_3,REJECT_VALID_4,
         REJECT_VALID_5,REJECT_VALID_6,REJECT_VALID_7,REJECT_VALID_8,REJECT_VALID_9,
         REJECT_VALID_10,REJECT_VALID_11,REJECT_VALID_12}
    };
    for(unsigned valid=0;valid<=1;++valid)for(unsigned code=0;code<=12;++code){
        char line[32],label[64];int n=snprintf(line,sizeof(line),"v1 %u %u\n",code,valid);
        assert(n>0&&n<(int)sizeof(line));snprintf(label,sizeof(label),"status-%u-valid-%u",code,valid);
        setup(true);status_bytes(line,(size_t)n);live_case(label,expected[valid][code]);
    }
    setup(true);live_case("absent-status",STATUS_ABSENT);
    setup(false);live_case("fresh-mount-absent-status",STATUS_ABSENT);assert(mount_calls==1);
    setup(true);rm(FW,true);live_case("absent-firmware-directory",STATUS_ABSENT);
    setup(true);rm(FW,true);link_at(FW,".");live_case("firmware-symlink-rejected",STATUS_UNSAFE);
    setup(true);link_at(STATUS,".");live_case("status-symlink-rejected",STATUS_UNSAFE);
    setup(true);mk(STATUS);live_case("directory-instead-of-status",STATUS_UNSAFE);
    setup(true);{char p[1024];path(p,STATUS);assert(!mkfifo(p,0600));}live_case("fifo-instead-of-status",STATUS_UNSAFE);
    setup(true);LINE("v1 1 1\n");bad_class=true;live_case("wrong-status-filesystem",STATUS_UNSAFE);
    setup(true);LINE("v1 1 1\n");chunk_read=true;live_case("fragmented-complete-line",SELECTED);
    setup(true);LINE("v1 1 1\n");property_error=true;live_case("read-failure-after-complete-looking-line",STATUS_READ_FAILED);
    setup(true);LINE("v1 1 1\n");property_error=true;sample_reads=1;live_case("initial-read-failure",STATUS_READ_FAILED);
    setup(true);LINE("");live_case("empty-status",BAD_RECORD);
    setup(true);LINE("v1 1 1");live_case("partial-line",BAD_RECORD);
    setup(true);LINE("v1 1 1\nx");live_case("trailing-byte",BAD_RECORD);
    setup(true);LINE("v1 1 1\n\n");live_case("extra-newline",BAD_RECORD);
    setup(true);LINE("v1 1 1\nv1 1 1\n");live_case("two-lines-oversize",STATUS_OVERSIZED);
    setup(true);LINE("v1 99999999999999999999999999 1\n");live_case("oversized-decimal",STATUS_OVERSIZED);
    setup(true);LINE("v2 1 1\n");live_case("unknown-version",UNKNOWN_VERSION);
    setup(true);LINE("v1 13 1\n");live_case("unknown-code",UNKNOWN_CODE);
    setup(true);LINE("v1 99 0\n");live_case("unknown-code-99",UNKNOWN_CODE);
    setup(true);LINE("v1 1 2\n");live_case("invalid-valid-field",BAD_RECORD);
    setup(true);LINE("v1 01 1\n");live_case("leading-zero",BAD_RECORD);
    setup(true);LINE("v1 +1 1\n");live_case("signed-code",BAD_RECORD);
    setup(true);LINE("v1 1\t1\n");live_case("tab",BAD_RECORD);
    setup(true);LINE("v1  1 1\n");live_case("double-space",BAD_RECORD);
    setup(true);LINE("v1 1 1\r\n");live_case("crlf",BAD_RECORD);
    setup(true);LINE("v1 1\0" "1\n");live_case("embedded-nul",BAD_RECORD);
    setup(true);LINE("v1 1 1\n");char near[sizeof(((struct utsname *)0)->release)];strcpy(near,EXPECTED_RELEASE);
    size_t last=strlen(near)-1;near[last]=near[last]=='x'?'y':'x';release=near;live_case("near-release",OTHER_RELEASE);assert(!opens);
    setup(true);LINE("v1 1 1\n");release="unrelated";live_case("wrong-release",OTHER_RELEASE);assert(!opens);
    if(strcmp(EXPECTED_RELEASE,"oneli-round40-fixture-not-a-kernel")){
        setup(true);LINE("v1 1 1\n");release="oneli-round40-fixture-not-a-kernel";live_case("round40-fixture-release-rejected",OTHER_RELEASE);assert(!opens);
    }
    setup(true);LINE("v1 1 1\n");uname_fail=true;live_case("uname-failure",UNAME_FAILED);assert(!opens);
    setup(true);LINE("v1 1 1\n");unterminated=true;live_case("unterminated-release",OTHER_RELEASE);assert(!opens);

    static const unsigned deadlines[]={41,67,93,119,145,171,197,223,249,275,301,327,353,379};
    for(unsigned i=0;i<sizeof(deadlines)/sizeof(*deadlines);++i){
        char label[64];snprintf(label,sizeof(label),"result-slot-%u-total-deadline",i+1);
        reset();reported=(enum result)(SELECTED+i);main_case(label,1,1,(int)deadlines[i],0);
    }
    for(int r=UNRUN;r<=WORKER_FAILED;++r){
        char label[64];snprintf(label,sizeof(label),"unknown-%d-total-deadline",r);
        reset();reported=(enum result)r;main_case(label,1,1,15,0);
    }
    reset();reported=OTHER_RELEASE;main_case("other-total-deadline",1,1,405,0);
    reset();reported=UNAME_FAILED;main_case("uname-failure-total-deadline",1,1,405,0);
    reset();expire=true;main_case("worker-timeout-total-deadline",1,1,15,0);
    reset();reported=SELECTED;fake_finish=10000;main_case("late-positive-rejected",1,1,15,0);
    reset();pipe_fail=true;main_case("pipe-failure-fallback",1,1,15,0);
    reset();fork_fail=true;main_case("fork-failure-fallback",1,1,15,0);
    reset();poll_fail=true;main_case("poll-failure-fallback",1,1,15,0);
    reset();read_fail=true;main_case("pipe-read-failure-fallback",1,1,15,0);
    reset();reported=(enum result)255;main_case("invalid-worker-result-fallback",1,1,15,0);
    reset();mock_pid=2;main_case("non-pid1-guard",3,0,0,0);assert(!pipe_calls&&!queries);
    reset();interrupts=2;main_case("absolute-sleep-eintr",1,1,41,0);
    reset();interrupts=128;main_case("absolute-interruption-limit-hold",2,0,0,0);
    reset();bad_sleep=true;main_case("absolute-sleep-failure-hold",2,0,0,0);
    reset();bad_clock=true;main_case("initial-clock-failure-relative-fallback",1,1,15,0);
    reset();returning_reboots=1;retry_interrupts=1;main_case("reboot-retry-remainder",1,2,41,56);
    reset();returning_reboots=2;main_case("two-reboot-returns-hold",2,2,41,56);
    reset();returning_reboots=1;retry_fail=true;main_case("retry-sleep-failure-hold",2,1,41,0);
    ipc_case("real-worker-result-pipe",instant,SELECTED,500);
    ipc_case("real-blocked-worker-bounded",blocked,OBS_TIMEOUT,100);
    setup(true);LINE("v1 1 1\n");block_read=true;
    int witness[2];assert(!__real_pipe2(witness,O_NONBLOCK|O_CLOEXEC));notify_fd=witness[1];
    int64_t start=now_ms();assert(start>=0);
    assert(collect(start+500,observe)==OBS_TIMEOUT);
    unsigned char marker=0;assert(__real_read(witness[0],&marker,1)==1 && marker==1);
    close(witness[0]);close(witness[1]);notify_fd=-1;
    assert(now_ms()-start<2000&&kills==1&&waits==1&&real_child>0);
    int status;pid_t child=__real_waitpid(real_child,&status,0);
    assert(child==real_child||(child==-1&&errno==ECHILD));
    clear_tree();pass("blocked-status-read-bounded");

    /* At the provisional +/-5 second tolerance, normal and retry windows
     * cannot overlap with another normal outcome. */
    for(unsigned a=0;a<16;++a)for(unsigned b=0;b<16;++b){
        int normal=15+26*(int)a, retry=30+26*(int)b;
        assert(abs(normal-retry)>10);
        if(a!=b)assert(abs(26*((int)a-(int)b))>10);
    }
    pass("timing-and-retry-windows-disjoint");
    printf("ADAPTER_STATUS_TEST_PASS cases=%u\n",cases);return 0;
}
