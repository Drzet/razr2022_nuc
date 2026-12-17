/* SPDX-License-Identifier: GPL-2.0-only */
/* Included by the existing pinned native-shell derivation. Root and sysfs
 * admission, LED and independent PID1 recovery are inherited unchanged. */
#include "supervisor.h"
#include "session-policy.h"
#include <sys/prctl.h>

static bool dp_ram_dir(const char *p)
{
    struct stat st;
    struct statfs fs;
    if(mkdir(p,0755)&&errno!=EEXIST)return false;
    return !lstat(p,&st)&&S_ISDIR(st.st_mode)&&!statfs(p,&fs)&&
        (fs.f_type==RAMFS_MAGIC||fs.f_type==TMPFS_MAGIC);
}
static bool dp_configured(struct descriptor_context *c)
{
    char p[PATH_MAX],q[PATH_MAX],r[PATH_MAX];
    unsigned char b[32];size_t n=0;
    return desc_path(p,sizeof(p),c->controller,"udc")&&
        desc_path(q,sizeof(q),p,c->udc)&&desc_path(r,sizeof(r),q,"state")&&
        desc_read_file(r,SYSFS_MAGIC,c->sid,true,b,sizeof(b),&n)&&
        n==11&&!memcmp(b,"configured\n",11);
}
static bool dp_exit_requested(void)
{
    struct stat st;
    return !lstat("/run/oneli-dp/exit-requested",&st)&&S_ISREG(st.st_mode)&&st.st_uid==0;
}
static bool dp_prepare_environment(int64_t end)
{
    struct stat st;struct statfs fs;
    if(!dp_ram_dir("/dev")||!dp_ram_dir("/run")||!dp_ram_dir("/run/oneli-dp")||
       !dp_ram_dir("/root")||!dp_ram_dir("/tmp")||
       lstat("/bin/busybox",&st)||!S_ISREG(st.st_mode)||st.st_uid||
       !(st.st_mode&0111)||statfs("/bin/busybox",&fs)||
       (fs.f_type!=RAMFS_MAGIC&&fs.f_type!=TMPFS_MAGIC))return false;
    /* A fresh devtmpfs provides actual DRM nodes, rather than static numbers.
     * It is mounted only after exact native/root admission. */
    if(mount("devtmpfs","/dev","devtmpfs",MS_NOSUID,"mode=0755")&&errno!=EBUSY)return false;
    if(!dp_ram_dir("/dev")||prctl(PR_SET_CHILD_SUBREAPER,1,0,0,0))return false;
    if(unlink("/run/oneli-dp/exit-requested")&&errno!=ENOENT)return false;
    pid_t p=fork();
    if(p==0){
        char *const a[]={"/bin/busybox","--install","-s","/bin",NULL};
        char *const e[]={"PATH=/bin","LANG=C",NULL};
        execve(a[0],a,e);_exit(127);
    }
    int64_t now=now_ms();
    return now>=0&&now<end&&shell_supervise(p,now+3000<end?now+3000:end,now_ms,until_ms);
}
static pid_t dp_spawn_shell(struct descriptor_context *c)
{
    int fd=acm_open(c);
    if(fd<0)return -1;
    pid_t p=fork();
    if(p==0){
        if(!shell_terminal(fd)||getuid()!=0||geteuid()!=0||
           !shell_limit(RLIMIT_CORE,0)||chdir("/root"))_exit(125);
        if(syscall(SYS_close_range,3,~0U,0))_exit(125);
        char *const a[]={"/bin/busybox","sh","-i",NULL};
        char *const e[]={"PATH=/opt/oneli-dp/bin:/bin","HOME=/root","USER=root",
            "LOGNAME=root","TERM=vt100","PS1=oneli: # ","LANG=C",NULL};
        static const char banner[]="\r\nOneli root RAM shell. dp-capture, dp-report, dp-exit.\r\n"
            "USB disconnect is not recovery; dp-exit explicitly requests it.\r\n";
        (void)!write(1,banner,sizeof(banner)-1);
        execve(a[0],a,e);_exit(127);
    }
    close(fd);
    return p;
}
static void dp_reap(pid_t *shell)
{
    int st;pid_t p;
    while((p=waitpid(-1,&st,WNOHANG))>0)
        if(p==*shell)*shell=-1;
}
static void dp_stop_shell(pid_t *shell,int64_t end)
{
    if(*shell<=0)return;
    /* The shell starts a new session. The capture starts a different
     * session and is reparented to this subreaper, so it is not killed. */
    (void)kill(-*shell,SIGHUP);
    (void)kill(*shell,SIGHUP);
    int64_t now=now_ms();
    if(now>=0&&now<end)
        (void)shell_supervise(*shell,now+500<end?now+500:end,now_ms,until_ms);
    else (void)kill(*shell,SIGKILL);
    /* Do not spawn a replacement until the original child has been reaped. */
    int status;pid_t p=waitpid(*shell,&status,WNOHANG);
    if(p==*shell||(p<0&&errno==ECHILD))*shell=-1;
}
static bool acm_session(struct descriptor_context *c,int64_t start)
{
    const int64_t end=start+ACM_SESSION_MS;
    if(!dp_prepare_environment(end))return false;
    pid_t shell=-1;
    int64_t retry=0;
    bool exiting=false;
    for(;;){
        dp_reap(&shell);
        int64_t now=now_ms();
        enum dp_action action=dp_session_action(now,end,dp_configured(c),shell>0,dp_exit_requested());
        if(action==DP_FINISH_EXIT||action==DP_FINISH_TIMEOUT){
            exiting=action==DP_FINISH_EXIT;
            dp_stop_shell(&shell,end);
            break;
        }
        if(action==DP_STOP_SHELL)dp_stop_shell(&shell,end);
        if(action==DP_START&&now>=retry){
            shell=dp_spawn_shell(c);
            retry=now+1000;
        }
        if(!until_ms(end-now>100?now+100:end))break;
    }
    dp_stop_shell(&shell,end);
    /* Allow the independent collector to notice exit and clean up scanout
     * before ordinary gadget teardown. The deadline is never extended. */
    if(exiting){
        struct stat st;int64_t now=now_ms();
        int64_t cutoff=now>=0&&now+18000<end?now+18000:end;
        while(now>=0&&now<cutoff&&!lstat("/run/oneli-dp/active",&st)){
            dp_reap(&shell);
            if(!until_ms(cutoff-now>100?now+100:cutoff))break;
            now=now_ms();
        }
    }
    return exiting&&shell<=0;
}
