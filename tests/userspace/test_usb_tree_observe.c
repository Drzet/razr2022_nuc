/* SPDX-License-Identifier: GPL-2.0-only */
/* Compile the production source in this TU to test its private functions.
 * Link-wrap all destructive calls; real directories are disposable fixtures. */
#define main diag_main
#include "../../userspace/usb-tree-observe/init.c"
#undef main
#include <assert.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <ftw.h>

static char root_path[512];
static bool mounted, writable, foreign, nonram, bad_id, bad_post_mount, bad_class, read_error, property_error;
static bool mount_fail, fake_time, fake_ipc, bad_clock, bad_sleep, retry_fail;
static bool uname_fail, unterminated, pipe_fail, fork_fail, poll_fail, read_fail, expire;
static const char *release = MAINLINE_RELEASE;
static int mock_pid = 1, mount_calls, opens, queries, sample_reads, interrupts, retry_interrupts;
static int reboots, returning_reboots, retries, kills, waits, pipe_calls;
static int64_t tick, reboot_at[2], fake_finish = 5500;
static enum result reported = STOCK_UNBOUND;
static pid_t real_child;
static unsigned cases;
static int terminal;
static void (*on_sleep)(void);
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
#define BASE "/sys/firmware/devicetree/base"
#define BUS BASE "/fabric"
#define W BUS "/wrapper"
#define C W "/child"
#define I BUS "/controller"
#define PD "/sys/bus/platform/devices"
#define DR "/sys/bus/platform/drivers"
#define DEV "/sys/devices"
static void prop(const char *node,const char *name,const void *data,size_t n)
{
    char p[1024];assert(snprintf(p,sizeof(p),"%s%s/%s",root_path,node,name)<(int)sizeof(p));
    FILE *f=fopen(p,"wb");assert(f);assert(fwrite(data,1,n,f)==n);assert(!fclose(f));
}
#define STR(node,name,value) prop(node,name,value,sizeof(value))
static void beprop(const char *node,const char *name,const uint32_t *v,size_t n)
{
    unsigned char b[64];assert(n<=16);
    for(size_t j=0;j<n;++j)for(unsigned k=0;k<4;++k)b[j*4+k]=(unsigned char)(v[j]>>(24-k*8));
    prop(node,name,b,n*4);
}
#define BE(node,name,...) do {const uint32_t v[]={__VA_ARGS__};beprop(node,name,v,sizeof(v)/sizeof(v[0]));}while(0)
static void class_tree(void)
{
    mk("/sys/firmware");mk("/sys/firmware/devicetree");mk(BASE);mk(BUS);
    mk("/sys/bus");mk("/sys/bus/platform");mk(PD);mk(DR);mk(DEV);
    mk(DR "/dwc3-qcom-legacy");mk(DR "/dwc3");mk(DR "/dwc3-qcom");mk(DR "/wrong");
    BE(BASE,"#address-cells",1);BE(BASE,"#size-cells",1);
    BE(BUS,"#address-cells",1);BE(BUS,"#size-cells",1);prop(BUS,"ranges","",0);
    STR(BUS,"compatible","simple-bus");
}
static void stock(void)
{
    mk(W);STR(W,"compatible","qcom,dwc-usb3-msm");BE(W,"reg",0xa600000,0x100000);
    BE(W,"#address-cells",1);BE(W,"#size-cells",1);prop(W,"ranges","",0);
    mk(C);STR(C,"compatible","snps,dwc3");BE(C,"reg",0xa600000,0xd93c);
}
static void integrated(void)
{
    mk(I);STR(I,"compatible","qcom,sm8450-dwc3\0qcom,snps-dwc3");BE(I,"reg",0xa600000,0xfc100);
}
static void abslink(const char *name,const char *target)
{
    char t[1024];path(t,target);link_at(name,t);
}
static void device(const char *alias,const char *of,const char *driver)
{
    char d[128],l[128],t[128];
    assert(snprintf(d,sizeof(d),DEV "/%s",alias)<(int)sizeof(d));mk(d);
    assert(snprintf(l,sizeof(l),PD "/%s",alias)<(int)sizeof(l));abslink(l,d);
    if(of){assert(snprintf(l,sizeof(l),"%s/of_node",d)<(int)sizeof(l));abslink(l,of);}
    else prop(d,"uevent","MODALIAS=platform:fixture\n",sizeof("MODALIAS=platform:fixture\n")-1);
    if(driver){assert(snprintf(t,sizeof(t),DR "/%s",driver)<(int)sizeof(t));
        assert(snprintf(l,sizeof(l),"%s/driver",d)<(int)sizeof(l));abslink(l,t);}
}
static int clear_cb(const char *p,const struct stat *st,int type,struct FTW *ftw)
{(void)st;(void)type;(void)ftw;return remove(p);}
static void clear_tree(void){assert(nftw(root_path,clear_cb,32,FTW_DEPTH|FTW_PHYS)==0);}
static void reset(void)
{
    mounted=writable=foreign=nonram=bad_id=bad_post_mount=bad_class=read_error=property_error=false;
    mount_fail=fake_time=fake_ipc=bad_clock=bad_sleep=retry_fail=false;
    uname_fail=unterminated=pipe_fail=fork_fail=poll_fail=read_fail=expire=false;
    release=MAINLINE_RELEASE; mock_pid=1; mount_calls=opens=queries=sample_reads=interrupts=retry_interrupts=0;
    reboots=returning_reboots=retries=kills=waits=pipe_calls=0;
    tick=1000; fake_finish=5500; reported=STOCK_UNBOUND; real_child=-1; terminal=0; on_sleep=NULL;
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
        if (bad_class && strstr(p,"/bus/platform/devices")) fs->f_type=TMPFS_MAGIC;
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
    if(on_sleep){void (*f)(void)=on_sleep;on_sleep=NULL;f();}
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
    if(!fake_ipc){if(property_error){char p[1024];fd_path(fd,p);if(strstr(p,"/controller/compatible")){errno=EIO;return -1;}}return __real_read(fd,buf,len);}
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
    if(expected==DRIVER_BOUND){assert(fd>=0&&id==2);close(fd);}close(root);clear_tree();pass(name);
}
static void tree_case(const char *name,enum result expected)
{
    char p[1024];path(p,"/sys");int fd=__real_open(p,DIR_FLAGS);assert(fd>=0);
    struct snapshot shot;enum result r=snapshot(fd,2,&shot);
    if(r!=expected)fprintf(stderr,"%s expected %d got %d\n",name,expected,r);
    assert(r==expected);close(fd);clear_tree();pass(name);
}
static void live_case(const char *name,enum result expected)
{
    fake_time=true;enum result r=observe();if(r!=expected)fprintf(stderr,"%s expected %d got %d\n",name,expected,r);
    assert(r==expected);clear_tree();pass(name);
}
static void late_binding(void){abslink(DEV "/alias/driver",DR "/dwc3-qcom");}
static void late_device(void){device("alias",I,NULL);}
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
static enum result instant(void){return DRIVER_BOUND;}
static void ipc_case(const char *name,enum result (*worker)(void),enum result expected,int ms)
{
    reset();int64_t start=now_ms();assert(start>=0);
    assert(collect(start+ms,worker)==expected);
    assert(now_ms()-start<2000&&kills==1&&waits==1&&real_child>0);
    int status;pid_t r=__real_waitpid(real_child,&status,0);assert(r==real_child||(r==-1&&errno==ECHILD));pass(name);
}

int main(void)
{
    setup(true);prep_case("existing-readonly-sysfs",DRIVER_BOUND,0);
    setup(false);prep_case("fresh-ram-placeholder-mount",DRIVER_BOUND,1);
    setup(true);writable=true;prep_case("existing-writable-sysfs-rejected",SYS_VERIFY_FAILED,0);
    setup(false);foreign=true;prep_case("foreign-mount-rejected",SYS_UNSAFE,0);
    setup(false);nonram=true;prep_case("nonram-root-rejected",SYS_UNSAFE,0);
    setup(false);bad_id=true;prep_case("unknown-mount-id-rejected",SYS_UNSAFE,0);
    setup(false);rm("/sys",true);link_at("/sys",".");prep_case("symlink-mountpoint-rejected",SYS_UNSAFE,0);
    setup(false);rm("/sys",true);prep_case("missing-mountpoint",SYS_UNSAFE,0);
    setup(false);link_at("/sys/placeholder",".");prep_case("nonempty-placeholder-rejected",SYS_UNSAFE,0);
    setup(false);mount_fail=true;prep_case("mount-failure",SYS_MOUNT_FAILED,1);
    setup(false);bad_post_mount=true;prep_case("postmount-verification-failure",SYS_VERIFY_FAILED,1);
    setup(true);stock();tree_case("stock-both-missing",STOCK_UNBOUND);
    setup(true);stock();mk(BUS "/key_swap");STR(BUS "/key_swap","compatible","mmi,key_swap");STR(BUS "/key_swap","status","disable");tree_case("stock-unrelated-key-swap",STOCK_UNBOUND);
    setup(true);stock();STR(W,"status","disable");tree_case("stock-invalid-wrapper-status",TREE_CONFLICT);
    setup(true);stock();STR(C,"status","disable");tree_case("stock-invalid-child-status",TREE_CONFLICT);
    setup(true);stock();STR(BUS,"status","disable");tree_case("stock-invalid-ancestor-status",TREE_CONFLICT);
    setup(true);stock();STR(W,"status","disabled");STR(BUS,"status","disable");tree_case("stock-invalid-above-disabled-wrapper",TREE_CONFLICT);
    setup(true);integrated();mk(BUS "/key_swap");STR(BUS "/key_swap","compatible","mmi,key_swap");STR(BUS "/key_swap","status","disable");tree_case("integrated-unrelated-key-swap",INTEGRATED_UNBOUND);
    setup(true);integrated();STR(I,"status","disable");tree_case("integrated-invalid-target-status",TREE_CONFLICT);
    setup(true);integrated();STR(BUS,"status","disable");tree_case("integrated-invalid-ancestor-status",TREE_CONFLICT);
    setup(true);integrated();STR(BUS,"status","disabled");STR(BASE,"status","disable");tree_case("integrated-invalid-above-disabled-ancestor",TREE_CONFLICT);
    setup(true);stock();device("not-address-a",W,NULL);device("not-address-b",C,NULL);tree_case("stock-both-unbound-resolved-aliases",STOCK_UNBOUND);
    setup(true);stock();device("a",W,"dwc3-qcom-legacy");device("b",C,"dwc3");tree_case("stock-both-bound",DRIVER_BOUND);
    setup(true);stock();device("a",W,"dwc3-qcom-legacy");tree_case("stock-wrapper-only-bound",TREE_CONFLICT);
    setup(true);stock();device("b",C,"dwc3");tree_case("stock-child-only-bound",TREE_CONFLICT);
    setup(true);stock();device("a",W,"dwc3-qcom");tree_case("stock-unexpected-wrapper-driver",BINDING_ERROR);
    setup(true);stock();STR(W,"status","disabled");tree_case("stock-disabled-wrapper",DISABLED);
    setup(true);stock();STR(C,"status","disabled");tree_case("stock-disabled-child",DISABLED);
    setup(true);integrated();tree_case("integrated-missing",INTEGRATED_UNBOUND);
    setup(true);integrated();device("alias",I,NULL);tree_case("integrated-unbound",INTEGRATED_UNBOUND);
    setup(true);integrated();device("alias",I,"dwc3-qcom");tree_case("integrated-bound",DRIVER_BOUND);
    setup(true);integrated();STR(BUS,"status","disabled");tree_case("disabled-ancestor",DISABLED);
    setup(true);integrated();STR(I,"status","disabled");device("alias",I,"dwc3-qcom");tree_case("disabled-but-bound-conflict",TREE_CONFLICT);
    setup(true);integrated();device("a600000.usb",BUS,"wrong");tree_case("basename-does-not-match",INTEGRATED_UNBOUND);
    setup(true);integrated();device("alias",I,"wrong");tree_case("wrong-driver",BINDING_ERROR);
    setup(true);integrated();device("alias",I,"dwc3-qcom");rm(DEV "/alias/driver",false);link_at(DEV "/alias/driver","missing");tree_case("dangling-driver",BINDING_ERROR);
    setup(true);integrated();device("alias",I,NULL);device("alias2",I,NULL);tree_case("duplicate-of-node-device",BINDING_ERROR);
    setup(true);integrated();device("alias",I,NULL);rm(DEV "/alias/of_node",false);link_at(DEV "/alias/of_node","missing");tree_case("dangling-of-node",BINDING_ERROR);
    setup(true);integrated();device("nonof",NULL,NULL);tree_case("unrelated-nonof",INTEGRATED_UNBOUND);
    setup(true);integrated();device("nonof",NULL,NULL);prop(DEV "/nonof","uevent","OF_FULLNAME=/fabric/controller\n",sizeof("OF_FULLNAME=/fabric/controller\n")-1);tree_case("missing-of-export",BINDING_ERROR);
    setup(true);integrated();device("nonof",NULL,NULL);prop(DEV "/nonof","uevent","",0);tree_case("empty-uevent-unknown",BINDING_ERROR);
    setup(true);integrated();STR(I,"compatible","qcom,sm8450-dwc3\0qcom,snps-dwc3\0extra");tree_case("extra-compatible-unknown",TREE_CONFLICT);
    setup(true);integrated();prop(I,"compatible","qcom,snps-dwc3",14);tree_case("unterminated-compatible",TREE_CONFLICT);
    setup(true);integrated();STR(I,"compatible","qcom,sm8450-dwc3\0\0qcom,snps-dwc3");tree_case("empty-compatible-token",TREE_CONFLICT);
    setup(true);integrated();prop(I,"status","okay",4);tree_case("malformed-status",TREE_CONFLICT);
    setup(true);integrated();prop(I,"reg","x",1);tree_case("malformed-reg",TREE_CONFLICT);
    setup(true);integrated();BE(I,"reg",0xb600000,0xfc100);tree_case("wrong-address",TREE_CONFLICT);
    setup(true);integrated();BE(BUS,"ranges",0,0xa600000,0x100000);BE(I,"reg",0,0xfc100);tree_case("translated-alternate-path",INTEGRATED_UNBOUND);
    setup(true);integrated();BE(BASE,"#address-cells",2);BE(BUS,"#address-cells",2);BE(BUS,"#size-cells",2);BE(I,"reg",0,0xa600000,0,0xfc100);tree_case("two-cell-address-size",INTEGRATED_UNBOUND);
    setup(true);integrated();rm(BUS "/ranges",false);tree_case("missing-address-map",TREE_CONFLICT);
    setup(true);integrated();stock();tree_case("conflicting-layouts",TREE_CONFLICT);
    setup(true);integrated();mk(BUS "/duplicate");STR(BUS "/duplicate","compatible","qcom,sm8450-dwc3\0qcom,snps-dwc3");BE(BUS "/duplicate","reg",0xa600000,0xfc100);tree_case("duplicate-controller",TREE_CONFLICT);
    setup(true);integrated();mk(BUS "/unknown");STR(BUS "/unknown","compatible","unknown,usb");BE(BUS "/unknown","reg",0xa600000,1);tree_case("conflicting-unknown-compatible",TREE_CONFLICT);
    setup(true);stock();rm(C "/compatible",false);tree_case("incomplete-stock-topology",TREE_CONFLICT);
    setup(true);integrated();bad_class=true;tree_case("wrong-platform-filesystem",BINDING_ERROR);
    setup(true);integrated();device("a",I,NULL);device("b",NULL,NULL);read_error=true;tree_case("partial-platform-scan",BINDING_ERROR);
    setup(true);integrated();property_error=true;tree_case("property-read-error",TREE_CONFLICT);
    setup(true);rm(BUS "/compatible",false);rm(BUS "/ranges",false);rm(BUS "/#address-cells",false);rm(BUS "/#size-cells",false);rm(BUS,true);rm(BASE "/#address-cells",false);rm(BASE "/#size-cells",false);rm(BASE,true);tree_case("missing-of-export-root",EXPORT_FAILED);
    setup(true);stock();live_case("stable-two-stock-samples",STOCK_UNBOUND);assert(tick==4000);
    setup(true);integrated();device("alias",I,"dwc3-qcom");live_case("stable-two-bound-samples",DRIVER_BOUND);assert(tick==4000);
    setup(true);integrated();device("alias",I,NULL);on_sleep=late_binding;live_case("late-binding-unknown",UNSTABLE);
    setup(true);integrated();on_sleep=late_device;live_case("late-device-same-code-unknown",UNSTABLE);
    setup(true);integrated();bad_sleep=true;live_case("sample-sleep-error",CLOCK_FAILED);
    setup(true);release=MAINLINE_RELEASE "-dirty";live_case("near-release",OTHER_RELEASE);assert(!opens);
    setup(true);uname_fail=true;live_case("uname-failure",UNAME_FAILED);assert(!opens);
    setup(true);unterminated=true;live_case("unterminated-release",OTHER_RELEASE);assert(!opens);
    reset();reported=DISABLED;main_case("disabled-total-deadline",1,1,45,0);
    reset();reported=STOCK_UNBOUND;main_case("stock-total-deadline",1,1,75,0);
    reset();reported=INTEGRATED_UNBOUND;main_case("integrated-total-deadline",1,1,105,0);
    reset();reported=DRIVER_BOUND;main_case("bound-total-deadline",1,1,135,0);
    reset();reported=EXPORT_FAILED;main_case("unknown-total-deadline",1,1,15,0);
    reset();reported=OTHER_RELEASE;main_case("other-total-deadline",1,1,165,0);
    reset();reported=UNAME_FAILED;main_case("uname-failure-total-deadline",1,1,165,0);
    reset();expire=true;main_case("worker-timeout-total-deadline",1,1,15,0);
    reset();reported=DRIVER_BOUND;fake_finish=10000;main_case("late-positive-rejected",1,1,15,0);
    reset();pipe_fail=true;main_case("pipe-failure-fallback",1,1,15,0);
    reset();fork_fail=true;main_case("fork-failure-fallback",1,1,15,0);
    reset();poll_fail=true;main_case("poll-failure-fallback",1,1,15,0);
    reset();read_fail=true;main_case("pipe-read-failure-fallback",1,1,15,0);
    reset();reported=(enum result)255;main_case("invalid-worker-result-fallback",1,1,15,0);
    reset();mock_pid=2;main_case("non-pid1-guard",3,0,0,0);assert(!pipe_calls&&!queries);
    reset();interrupts=2;main_case("absolute-sleep-eintr",1,1,75,0);
    reset();interrupts=128;main_case("absolute-interruption-limit-hold",2,0,0,0);
    reset();bad_sleep=true;main_case("absolute-sleep-failure-hold",2,0,0,0);
    reset();bad_clock=true;main_case("initial-clock-failure-relative-fallback",1,1,15,0);
    reset();returning_reboots=1;retry_interrupts=1;main_case("reboot-retry-remainder",1,2,75,90);
    reset();returning_reboots=2;main_case("two-reboot-returns-hold",2,2,75,90);
    reset();returning_reboots=1;retry_fail=true;main_case("retry-sleep-failure-hold",2,1,75,0);
    ipc_case("real-worker-result-pipe",instant,DRIVER_BOUND,500);
    ipc_case("real-blocked-worker-bounded",blocked,OBS_TIMEOUT,100);
    printf("USB_TREE_OBSERVE_TEST_PASS cases=%u\n",cases);return 0;
}
