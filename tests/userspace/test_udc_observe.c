/* SPDX-License-Identifier: GPL-2.0-only */
/* Compile the production source in this TU to test its private functions.
 * Link-wrap all destructive calls; real directories are disposable fixtures. */
#define main diag_main
#include "../../userspace/udc-observe/init.c"
#undef main
#include <assert.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>

static char root_path[512];
static bool mounted, writable, foreign, nonram, bad_id, bad_post_mount, bad_class, read_error;
static bool mount_fail, fake_time, fake_ipc, bad_clock, bad_sleep, retry_fail;
static bool uname_fail, unterminated, pipe_fail, fork_fail, poll_fail, read_fail, expire;
static const char *release = MAINLINE_RELEASE;
static int mock_pid = 1, mount_calls, opens, queries, sample_reads, interrupts, retry_interrupts;
static int reboots, returning_reboots, retries, kills, waits, pipe_calls;
static int64_t tick, reboot_at[2], fake_finish = 5500;
static enum result reported = EMPTY;
static pid_t real_child;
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
static void class_tree(void)
{
    mk("/sys/class"); mk("/sys/class/udc"); mk("/sys/devices"); mk("/sys/devices/a"); mk("/sys/devices/b");
}
static void clear_tree(void)
{
    /* Only these fixed fixture names are ever created. */
    const char *links[] = {"/sys/class/udc/a", "/sys/class/udc/b", "/sys/class/udc/bad", "/sys/placeholder"};
    const char *dirs[] = {"/sys/class/udc/a", "/sys/devices/a", "/sys/devices/b", "/sys/devices", "/sys/class/udc", "/sys/class", "/sys"};
    char p[1024];
    for (size_t i=0;i<sizeof(links)/sizeof(*links);++i) { path(p,links[i]); (void)unlink(p); }
    for (size_t i=0;i<sizeof(dirs)/sizeof(*dirs);++i) { path(p,dirs[i]); (void)rmdir(p); }
    path(p,"/sys"); (void)unlink(p);
    assert(rmdir(root_path) == 0);
}
static void reset(void)
{
    mounted=writable=foreign=nonram=bad_id=bad_post_mount=bad_class=read_error=false;
    mount_fail=fake_time=fake_ipc=bad_clock=bad_sleep=retry_fail=false;
    uname_fail=unterminated=pipe_fail=fork_fail=poll_fail=read_fail=expire=false;
    release=MAINLINE_RELEASE; mock_pid=1; mount_calls=opens=queries=sample_reads=interrupts=retry_interrupts=0;
    reboots=returning_reboots=retries=kills=waits=pipe_calls=0;
    tick=1000; fake_finish=5500; reported=EMPTY; real_child=-1; terminal=0;
}
static void setup(bool ready)
{
    reset(); strcpy(root_path,"/tmp/udc-test-XXXXXX"); assert(mkdtemp(root_path));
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
        if (bad_class && strstr(p,"/class/udc")) fs->f_type=TMPFS_MAGIC;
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
    if (read_error && strstr(p,"/class/udc") && sample_reads++ >= 3) {errno=EIO;return NULL;}
    return __real_readdir(d);
}
int __wrap_uname(struct utsname *u)
{
    ++queries; memset(u,0,sizeof(*u));
    if(unterminated) memset(u->release,'x',sizeof(u->release)); else strcpy(u->release,release);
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
    if(!fake_ipc)return __real_read(fd,buf,len);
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
    if(expected==SINGLE){assert(fd>=0&&id==2);close(fd);}close(root);clear_tree();pass(name);
}
static void sample_case(const char *name,enum result expected)
{
    char p[1024];path(p,"/sys");int fd=__real_open(p,DIR_FLAGS);assert(fd>=0);
    struct sample s=sample_udc(fd,2);assert(s.result==expected);
    if(expected==SINGLE)assert(!strcmp(s.name,"a")&&s.ino!=0);
    close(fd);clear_tree();pass(name);
}
static void classify_case(const char *name,const char *pattern,enum result expected)
{
    struct sample s[SAMPLES]={0};assert(strlen(pattern)==SAMPLES);
    for(unsigned i=0;i<SAMPLES;++i){s[i].result=pattern[i]=='0'?EMPTY:pattern[i]=='m'?MULTIPLE:pattern[i]=='e'?READ_FAILED:SINGLE;
        strcpy(s[i].name,pattern[i]=='b'?"b":"a");s[i].ino=pattern[i]=='r'?2:1;s[i].dev=1;}
    assert(classify(s)==expected);pass(name);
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
static enum result instant(void){return SINGLE;}
static void ipc_case(const char *name,enum result (*worker)(void),enum result expected,int ms)
{
    reset();int64_t start=now_ms();assert(start>=0);
    assert(collect(start+ms,worker)==expected);
    assert(now_ms()-start<2000&&kills==1&&waits==1&&real_child>0);
    int status;pid_t r=__real_waitpid(real_child,&status,0);assert(r==real_child||(r==-1&&errno==ECHILD));pass(name);
}

int main(void)
{
    setup(true);prep_case("existing-readonly-sysfs",SINGLE,0);
    setup(false);prep_case("fresh-ram-placeholder-mount",SINGLE,1);
    setup(true);writable=true;prep_case("existing-writable-sysfs-rejected",SYS_VERIFY_FAILED,0);
    setup(false);foreign=true;prep_case("foreign-mount-rejected",SYS_UNSAFE,0);
    setup(false);nonram=true;prep_case("nonram-root-rejected",SYS_UNSAFE,0);
    setup(false);bad_id=true;prep_case("unknown-mount-id-rejected",SYS_UNSAFE,0);
    setup(false);rm("/sys",true);link_at("/sys",".");prep_case("symlink-mountpoint-rejected",SYS_UNSAFE,0);
    setup(false);rm("/sys",true);prep_case("missing-mountpoint",SYS_UNSAFE,0);
    setup(false);link_at("/sys/placeholder","/tmp");prep_case("nonempty-placeholder-rejected",SYS_UNSAFE,0);
    setup(false);mount_fail=true;prep_case("mount-failure",SYS_MOUNT_FAILED,1);
    setup(false);bad_post_mount=true;prep_case("postmount-verification-failure",SYS_VERIFY_FAILED,1);
    setup(true);sample_case("empty-class",EMPTY);
    setup(true);link_at("/sys/class/udc/a","../../devices/a");sample_case("resolved-class-symlink",SINGLE);
    setup(true);link_at("/sys/class/udc/a","../../devices/a");link_at("/sys/class/udc/b","../../devices/b");sample_case("multiple-resolved-controllers",MULTIPLE);
    setup(true);link_at("/sys/class/udc/a","../../devices/missing");sample_case("dangling-symlink",UNRESOLVED);
    setup(true);mk("/sys/class/udc/a");sample_case("non-symlink-entry",UNRESOLVED);
    setup(true);rm("/sys/class/udc",true);sample_case("missing-class",CLASS_ABSENT);
    setup(true);bad_class=true;sample_case("wrong-class-filesystem",CLASS_UNSAFE);
    setup(true);link_at("/sys/class/udc/a","../../devices/a");read_error=true;sample_case("partial-directory-read-error",READ_FAILED);
    classify_case("six-empty","000000",EMPTY);
    classify_case("six-single","aaaaaa",SINGLE);
    classify_case("deferred-final-two","0000aa",SINGLE);
    classify_case("only-final-single","00000a",UNSTABLE);
    classify_case("disappeared","aaa000",UNSTABLE);
    classify_case("changed-name","aaaabb",UNSTABLE);
    classify_case("changed-target-inode","aaaarr",UNSTABLE);
    classify_case("multiple-at-any-sample","00maaa",MULTIPLE);
    classify_case("read-error-at-any-sample","0000ea",READ_FAILED);
    setup(true);fake_time=true;assert(observe()==EMPTY&&tick==6000&&queries==1&&opens==1);clear_tree();pass("six-actual-samples-empty");
    setup(true);fake_time=true;link_at("/sys/class/udc/a","../../devices/a");assert(observe()==SINGLE&&tick==6000);clear_tree();pass("six-actual-samples-single");
    setup(true);fake_time=true;release=MAINLINE_RELEASE "-dirty";assert(observe()==OTHER_RELEASE&&opens==0);clear_tree();pass("near-release-no-observation");
    setup(true);fake_time=true;release="5.10.233-android12-9-00008-gf5ac1bdc50ed-ab13743812";assert(observe()==OTHER_RELEASE&&opens==0);clear_tree();pass("stock-no-observation");
    setup(true);fake_time=true;uname_fail=true;assert(observe()==UNAME_FAILED&&opens==0);clear_tree();pass("uname-failure-no-observation");
    setup(true);fake_time=true;unterminated=true;assert(observe()==OTHER_RELEASE&&opens==0);clear_tree();pass("unterminated-release-no-observation");
    setup(true);fake_time=true;bad_clock=true;assert(observe()==CLOCK_FAILED);clear_tree();pass("observer-clock-failure");
    setup(true);fake_time=true;bad_sleep=true;assert(observe()==CLOCK_FAILED);clear_tree();pass("observer-sleep-failure");
    reset();reported=EMPTY;main_case("empty-total-deadline",1,1,45,0);
    reset();reported=SINGLE;main_case("single-total-deadline",1,1,75,0);
    reset();reported=CLASS_ABSENT;main_case("indeterminate-total-deadline",1,1,15,0);
    reset();reported=OTHER_RELEASE;main_case("other-total-deadline",1,1,105,0);
    reset();reported=UNAME_FAILED;main_case("uname-failure-total-deadline",1,1,105,0);
    reset();expire=true;main_case("worker-timeout-total-deadline",1,1,15,0);
    reset();reported=SINGLE;fake_finish=10000;main_case("late-positive-rejected",1,1,15,0);
    reset();pipe_fail=true;main_case("pipe-failure-fallback",1,1,15,0);
    reset();fork_fail=true;main_case("fork-failure-fallback",1,1,15,0);
    reset();poll_fail=true;main_case("poll-failure-fallback",1,1,15,0);
    reset();read_fail=true;main_case("pipe-read-failure-fallback",1,1,15,0);
    reset();reported=(enum result)255;main_case("invalid-worker-result-fallback",1,1,15,0);
    reset();mock_pid=2;main_case("non-pid1-guard",3,0,0,0);assert(!pipe_calls&&!queries);
    reset();interrupts=2;main_case("absolute-sleep-eintr",1,1,45,0);
    reset();interrupts=128;main_case("absolute-interruption-limit-hold",2,0,0,0);
    reset();bad_sleep=true;main_case("absolute-sleep-failure-hold",2,0,0,0);
    reset();bad_clock=true;main_case("initial-clock-failure-relative-fallback",1,1,15,0);
    reset();returning_reboots=1;retry_interrupts=1;main_case("reboot-retry-remainder",1,2,45,60);
    reset();returning_reboots=2;main_case("two-reboot-returns-hold",2,2,45,60);
    reset();returning_reboots=1;retry_fail=true;main_case("retry-sleep-failure-hold",2,1,45,0);
    ipc_case("real-worker-result-pipe",instant,SINGLE,500);
    ipc_case("real-blocked-worker-bounded",blocked,OBS_TIMEOUT,100);
    printf("UDC_OBSERVE_TEST_PASS cases=%u\n",cases);return 0;
}
