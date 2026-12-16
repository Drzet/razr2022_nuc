/* SPDX-License-Identifier: GPL-2.0-only */
/* Private RAM environment. Shared by the actual session and root-only host
 * fixture; never mount a block device or copy host device nodes. */
#ifndef ONELI_SHELL_ENVIRONMENT
#define ONELI_SHELL_ENVIRONMENT
#include <sys/mount.h>
#include <sys/stat.h>
#include <sys/statfs.h>
#include <sys/statvfs.h>
#include <sys/sysmacros.h>
#include <sys/syscall.h>
#include <linux/magic.h>
#include <grp.h>
#include <stdio.h>
#include <string.h>
#include <stdint.h>
#include "supervisor.h"

#define SHELL_ROOT "/oneli-shell-root"
#define SHELL_UID 1000
#define SHELL_GID 1000
#define SHELL_TOOLS "ash sh uname id pwd ls cat head tail less grep find sort uniq cut tr sed awk wc printf echo readlink realpath stat df du free ps top uptime date sleep usleep kill nice renice timeout time mkdir rmdir touch cp mv rm ln chmod chown basename dirname tee xargs env expr test true false seq which vi hexdump od strings sha256sum md5sum cmp diff tar gzip gunzip zcat sync dmesg stty reset clear whoami"
static bool shell_file(const char *path,const void *data,size_t n)
{
    int fd=open(path,O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW|O_CLOEXEC,0644);
    if(fd<0)return false;
    const char *p=data;bool ok=true;
    while(n){
        ssize_t z=write(fd,p,n);
        if(z<0&&errno==EINTR)continue;
        if(z<=0||(size_t)z>n){ok=false;break;}
        p+=z;n-=(size_t)z;
    }
    if(close(fd))ok=false;
    return ok;
}
static bool shell_fs(const char *path,long type,bool ro)
{
    struct statfs s;
    return !statfs(path,&s)&&s.f_type==type&&(!ro||(s.f_flags&ST_RDONLY));
}
static bool shell_make_nodes(void)
{
    /* Linux device-number ABI (Documentation/admin-guide/devices.txt).
     * tty is the calling process's controlling terminal, not a disk. */
    static const struct {const char *name;unsigned major,minor;} nodes[]={
        {"dev/null",1,3},{"dev/zero",1,5},{"dev/random",1,8},
        {"dev/urandom",1,9},{"dev/tty",5,0}};
    for(size_t i=0;i<sizeof(nodes)/sizeof(*nodes);i++)
        if(mknod(nodes[i].name,S_IFCHR|0666,makedev(nodes[i].major,nodes[i].minor))||
           chmod(nodes[i].name,0666))return false;
    return !symlink("/proc/self/fd","dev/fd")&&
           !symlink("/proc/self/fd/0","dev/stdin")&&
           !symlink("/proc/self/fd/1","dev/stdout")&&
           !symlink("/proc/self/fd/2","dev/stderr");
}
static bool shell_setup(const char *root,const char *sys_source,const char *log,size_t logn)
{
    /* Caller is a new mount+PID+network namespace's init. The production
     * caller first checks root/bin/busybox against the verified RAM mount. */
    if(mount(NULL,"/",NULL,MS_REC|MS_PRIVATE,NULL)||chdir(root))return false;
    umask(022);
    static const char *dirs[]={"proc","sys","dev","run","etc","work"};
    for(size_t i=0;i<sizeof(dirs)/sizeof(*dirs);i++)
        if(mkdir(dirs[i],0755))return false;
    if(mount("proc","proc","proc",MS_RDONLY|MS_NODEV|MS_NOSUID|MS_NOEXEC,"hidepid=2")||
       !shell_fs("proc",PROC_SUPER_MAGIC,true)||
       mount(sys_source,"sys",NULL,MS_BIND,NULL)||
       mount(NULL,"sys",NULL,MS_BIND|MS_REMOUNT|MS_RDONLY|MS_NODEV|MS_NOSUID|MS_NOEXEC,NULL)||
       !shell_fs("sys",SYSFS_MAGIC,true)||
       mount("tmpfs","work","tmpfs",MS_NODEV|MS_NOSUID,"size=64m,mode=0700,uid=1000,gid=1000")||
       !shell_fs("work",TMPFS_MAGIC,false))return false;
    if(!shell_make_nodes()||symlink("work","tmp"))return false;
    static const char passwd[]="root:x:0:0:root:/:/bin/sh\noneli:x:1000:1000:Oneli RAM session:/work:/bin/sh\n";
    static const char group[]="root:x:0:\noneli:x:1000:\n";
    static const char motd[]="Native oneli RAM shell. Storage and network unavailable. System views read-only.\n"
        "Kernel log snapshot: /run/kernel.log. Working directory: /work. Type exit to recover.\n";
    if(!shell_file("etc/passwd",passwd,sizeof(passwd)-1)||
       !shell_file("etc/group",group,sizeof(group)-1)||
       !shell_file("etc/motd",motd,sizeof(motd)-1)||
       !shell_file("run/kernel.log",log,logn))return false;
    char tools[]=SHELL_TOOLS,*save=NULL;
    for(char *t=strtok_r(tools," ",&save);t;t=strtok_r(NULL," ",&save)){
        char path[128];int n=snprintf(path,sizeof(path),"bin/%s",t);
        if(n<=0||(size_t)n>=sizeof(path)||symlink("busybox",path))return false;
    }
    return !chroot(".")&&!chdir("/work");
}
static bool shell_drop(void)
{
    /* Real/effective/saved IDs all change; no set-ID binaries or inherited
     * capabilities. Limits contain accidental resource exhaustion. */
    if(!shell_limit(RLIMIT_CORE,0)||!shell_limit(RLIMIT_NOFILE,128)||
       !shell_limit(RLIMIT_NPROC,64)||!shell_limit(RLIMIT_FSIZE,64*1024*1024)||
       !shell_limit(RLIMIT_AS,256*1024*1024)||
       setgroups(0,NULL)||setresgid(SHELL_GID,SHELL_GID,SHELL_GID)||
       setresuid(SHELL_UID,SHELL_UID,SHELL_UID)||
       prctl(PR_SET_NO_NEW_PRIVS,1,0,0,0)||getuid()!=SHELL_UID||geteuid()!=SHELL_UID||
       getgid()!=SHELL_GID||getegid()!=SHELL_GID)return false;
    return true;
}
static void shell_exec(int tty)
{
    if(!shell_terminal(tty)||!shell_drop())_exit(125);
    if(syscall(SYS_close_range,3,~0U,0))_exit(125);
    char *const argv[]={"/bin/sh","-i",NULL};
    char *const env[]={"PATH=/bin","HOME=/work","TMPDIR=/tmp","USER=oneli",
        "LOGNAME=oneli","TERM=vt100","PS1=oneli:\\w $ ","LANG=C",NULL};
    /* Ordinary shell, no command filter; local tty only. */
    execve("/bin/sh",argv,env);
    _exit(127);
}
#endif
