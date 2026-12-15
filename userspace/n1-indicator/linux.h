/* SPDX-License-Identifier: GPL-2.0-only */
/* Include after the verified descriptor transport, which supplies desc_fs,
 * desc_read_fd, desc_equals, desc_path, mount_id, verified_sysfs, now_ms,
 * until_ms, DIR_FLAGS and dot. No old entry or contract changed. */
#ifndef ONELI_INDICATOR_LINUX_H
#define ONELI_INDICATOR_LINUX_H
#include "milestone.h"
#include <sched.h>
#include <sys/mman.h>
#define IND_SYS "/oneli-indicator-sys"
#define IND_OF IND_SYS "/firmware/devicetree/base"
#define IND_CTL IND_OF "/soc@0/spmi@c400000/pmic@2/led-controller@ee00"
#define IND_NODE IND_CTL "/led-0"
#define IND_CLASS IND_SYS "/class/leds"
#define IND_NAME "white:flash"
/* Retained config fa8dec98 has CONFIG_LEDS_TRIGGERS=y. Missing is failure. */
#define IND_TRIGGERS_ABSENT_PROVED 0
struct ind_linux { int fd; uint64_t mid; bool owned,mounted; };
static struct ind_mail *indicator_mail;
static bool ind_dir(const char *path,uint64_t mid)
{
    int fd=open(path,DIR_FLAGS|O_NOFOLLOW);
    bool ok=desc_fs(fd,SYSFS_MAGIC,mid,false);
    if(fd>=0&&close(fd))ok=false;
    return ok;
}
static bool ind_u32(const char *path,uint64_t mid,uint32_t value)
{
    unsigned char b[4]={(unsigned char)(value>>24),(unsigned char)(value>>16),
        (unsigned char)(value>>8),(unsigned char)value};
    return desc_equals(path,SYSFS_MAGIC,mid,false,b,sizeof(b));
}
static bool ind_absent(const char *path)
{
    struct stat st;
    return lstat(path,&st)<0&&errno==ENOENT;
}
/* LED class creates the device before device_set_node(), so child
 * of_node link may be absent. Bind exact parent OF link + driver + single
 * DT child + single class LED + expected class name. If child link exists,
 * it too must match. Any ambiguity skips the indicator. */
static bool ind_only_child(const char *path,uint64_t mid,bool dt)
{
    int fd=open(path,DIR_FLAGS|O_NOFOLLOW);
    if(!desc_fs(fd,SYSFS_MAGIC,mid,false)){if(fd>=0)close(fd);return false;}
    DIR *d=fdopendir(fd);
    if(!d){close(fd);return false;}
    unsigned count=0,entries=0;bool ok=true;
    for(;;){
        errno=0;struct dirent *e=readdir(d);
        if(!e){if(errno)ok=false;break;}
        if(dot(e->d_name))continue;
        if(++entries>64){ok=false;break;}
        if(dt){
            struct stat st;
            if(fstatat(fd,e->d_name,&st,AT_SYMLINK_NOFOLLOW)){ok=false;break;}
            if(S_ISREG(st.st_mode))continue;
            if(!S_ISDIR(st.st_mode)||strcmp(e->d_name,"led-0")){ok=false;break;}
        }else if(strcmp(e->d_name,IND_NAME)){ok=false;break;}
        ++count;
    }
    if(closedir(d))ok=false;
    return ok&&count==1;
}
static bool ind_link(const char *base,const char *leaf,char *out,uint64_t mid)
{
    char p[PATH_MAX];
    return desc_path(p,sizeof(p),base,leaf)&&realpath(p,out)&&
        !strncmp(out,IND_SYS "/",sizeof(IND_SYS))&&ind_dir(out,mid);
}
static bool ind_linux_identity(struct ind_linux *c)
{
    uint64_t mid=c->mid;
    static const char root[]="motorola,oneli\0qcom,sm8475";
    static const char compat[]="qcom,pm8350c-flash-led\0qcom,spmi-flash-led";
    if(!desc_equals(IND_OF "/compatible",SYSFS_MAGIC,mid,false,root,sizeof(root))||
       !ind_dir(IND_CTL,mid)||!ind_dir(IND_NODE,mid)||
       !desc_equals(IND_CTL "/compatible",SYSFS_MAGIC,mid,false,compat,sizeof(compat))||
       !desc_equals(IND_CTL "/status",SYSFS_MAGIC,mid,false,"okay",5)||
       !ind_u32(IND_CTL "/reg",mid,0xee00)||!ind_only_child(IND_CTL,mid,true)||
       !desc_equals(IND_NODE "/function",SYSFS_MAGIC,mid,false,"flash",6)||
       !ind_u32(IND_NODE "/color",mid,0)||!ind_u32(IND_NODE "/led-sources",mid,1)||
       !ind_u32(IND_NODE "/led-max-microamp",mid,5000)||
       !ind_u32(IND_NODE "/flash-max-microamp",mid,100000)||
       !ind_u32(IND_NODE "/flash-max-timeout-us",mid,100000)||
       !ind_absent(IND_NODE "/linux,default-trigger")||
       !ind_absent(IND_NODE "/default-state")||
       !ind_only_child(IND_CLASS,mid,false))return false;
    char led[PATH_MAX],parent[PATH_MAX],p[PATH_MAX],resolved[PATH_MAX],tmp[PATH_MAX];
    if(!ind_link(IND_CLASS,IND_NAME,led,mid)||
       strncmp(led,IND_SYS "/devices/",sizeof(IND_SYS "/devices/")-1)||
       !ind_link(led,"device",parent,mid)||
       !desc_path(tmp,sizeof(tmp),parent,"leds")||
       !desc_path(p,sizeof(p),tmp,IND_NAME)||strcmp(p,led)||
       !ind_link(parent,"of_node",resolved,mid)||strcmp(resolved,IND_CTL)||
       !ind_link(parent,"driver",resolved,mid)||
       strcmp(resolved,IND_SYS "/bus/platform/drivers/leds-qcom-flash")||
       !desc_path(p,sizeof(p),led,"of_node"))return false;
    if(!ind_absent(p)&&(!ind_link(led,"of_node",resolved,mid)||strcmp(resolved,IND_NODE)))
        return false;
    int fd=open(led,DIR_FLAGS|O_NOFOLLOW);
    if(!desc_fs(fd,SYSFS_MAGIC,mid,false)){if(fd>=0)close(fd);return false;}
    c->fd=fd;return true;
}
static bool ind_origin(uint64_t *rid,uint64_t *sid)
{
    int root=open("/",DIR_FLAGS|O_NOFOLLOW),sys=-1;
    struct statfs fs;bool ok=false;
    if(root>=0&&!fstatfs(root,&fs)&&(fs.f_type==RAMFS_MAGIC||fs.f_type==TMPFS_MAGIC)&&
       mount_id(root,rid)){
        sys=openat(root,"sys",DIR_FLAGS|O_NOFOLLOW);
        ok=sys>=0&&mount_id(sys,sid)&&*rid!=*sid&&verified_sysfs(sys,*sid);
    }
    if(sys>=0&&close(sys))ok=false;
    if(root>=0&&close(root))ok=false;
    return ok;
}
static bool ind_linux_prepare(void *opaque)
{
    struct ind_linux *c=opaque;
    uint64_t rid,sid;struct statfs fs;
    /* sysfs superblocks are keyed by kernfs root and network namespace.
     * A second mount in the old netns can share its RO superblock. A fresh
     * private netns selects a distinct superblock, without sockets or
     * configuring interfaces; the parent and gadget stay in original ns.
     * Recheck copied RO sysfs and RAM mount IDs after unshare. */
    if(!ind_origin(&rid,&sid)||unshare(CLONE_NEWNS|CLONE_NEWNET)||
       mount(NULL,"/",NULL,MS_REC|MS_PRIVATE,NULL)||!ind_origin(&rid,&sid))return false;
    /* Never remount the parent's verified RO /sys or its superblock. */
    if(mkdir(IND_SYS,0700))return false;
    c->owned=true;
    if(mount("sysfs",IND_SYS,"sysfs",MS_NODEV|MS_NOSUID|MS_NOEXEC,NULL))return false;
    c->mounted=true;
    int fd=open(IND_SYS,DIR_FLAGS|O_NOFOLLOW);
    bool ok=fd>=0&&mount_id(fd,&c->mid)&&c->mid!=rid&&c->mid!=sid&&
        desc_fs(fd,SYSFS_MAGIC,c->mid,false)&&!fstatfs(fd,&fs)&&!(fs.f_flags&ST_RDONLY);
    if(fd>=0&&close(fd))ok=false;
    return ok&&ind_linux_identity(c);
}
static bool ind_linux_read(void *opaque,enum ind_attr a,char *buf,size_t cap)
{
    struct ind_linux *c=opaque;size_t n=0;
    if(c->fd<0||a>=IND_ATTRS||cap<2)return false;
    int fd=openat(c->fd,ind_names[a],O_RDONLY|O_CLOEXEC|O_NOFOLLOW|O_NONBLOCK);
    if(fd<0&&errno==ENOENT&&a==IND_TRIGGER&&IND_TRIGGERS_ABSENT_PROVED){
        if(cap<8)return false;
        memcpy(buf,"[none]\n",8);return true;
    }
    struct stat st;
    bool ok=desc_fs(fd,SYSFS_MAGIC,c->mid,false)&&!fstat(fd,&st)&&S_ISREG(st.st_mode)&&
        desc_read_fd(fd,(unsigned char*)buf,cap-1,&n)&&!memchr(buf,0,n);
    if(fd>=0&&close(fd))ok=false;
    if(ok)buf[n]=0;
    return ok;
}
static bool ind_linux_write(void *opaque,enum ind_attr a,const char *value,int64_t end)
{
    struct ind_linux *c=opaque;
    /* Closed write vocabulary. No brightness, trigger or raw register I/O. */
    if(c->fd<0||!((a==IND_CURRENT&&!strcmp(value,"50000\n"))||
       (a==IND_TIMEOUT&&!strcmp(value,"50000\n"))||
       (a==IND_STROBE&&(!strcmp(value,"1\n")||!strcmp(value,"0\n")))))return false;
    int fd=openat(c->fd,ind_names[a],O_WRONLY|O_CLOEXEC|O_NOFOLLOW|O_NONBLOCK);
    struct stat st;size_t n=strlen(value);
    int64_t now;
    bool ok=desc_fs(fd,SYSFS_MAGIC,c->mid,false)&&!fstat(fd,&st)&&S_ISREG(st.st_mode)&&
        (now=now_ms())>=0&&now<end&&write(fd,value,n)==(ssize_t)n;
    if(fd>=0&&close(fd))ok=false;
    return ok;
}
static int64_t ind_linux_now(void *unused){(void)unused;return now_ms();}
static bool ind_linux_sleep(void *unused,int64_t t){(void)unused;return until_ms(t);}
static void ind_linux_finish(void *opaque)
{
    struct ind_linux *c=opaque;
    if(c->fd>=0){(void)close(c->fd);c->fd=-1;}
    if(c->mounted){
        if(!ind_dir(IND_SYS,c->mid)||umount2(IND_SYS,0))return;
        c->mounted=false;
    }
    if(c->owned)(void)rmdir(IND_SYS);
}
static void __attribute__((used,retain)) indicator_worker(int64_t start)
{
    struct ind_linux c={.fd=-1};
    static const struct ind_ops ops={ind_linux_now,ind_linux_sleep,ind_linux_prepare,
        ind_linux_read,ind_linux_write,ind_linux_finish};
    ind_cycle(&ops,&c,indicator_mail,start);
}
static void indicator_prepare(enum result identity,enum result report,int64_t start,int64_t deadline)
{
    if(!INDICATOR_PRODUCER_BOUND||strcmp(EXPECTED_RELEASE,DESCRIPTOR_RELEASE)||
       identity!=SELECTED||report!=SELECTED||
       start<0||start>INT64_MAX-41000||deadline!=start+41000||indicator_mail)return;
    int64_t now=now_ms();
    if(now<start||now>=start+OBSERVE_MS)return;
    /* Allocate before the unchanged USB fork so its child inherits mailbox.
     * Failure is omission only. No LED operation or wait in this parent. */
    void *p=mmap(NULL,sizeof(struct ind_mail),PROT_READ|PROT_WRITE,
                 MAP_SHARED|MAP_ANONYMOUS,-1,0);
    if(p==MAP_FAILED)return;
    indicator_mail=p;
    atomic_init(&indicator_mail->stage,1);
}
static void indicator_bound(void)
{
    /* Called only after successful exact CHECK_BIND readback. */
    if(INDICATOR_PRODUCER_BOUND)ind_publish_bound(indicator_mail);
}
static void indicator_start(int64_t start)
{
    if(!INDICATOR_PRODUCER_BOUND||!indicator_mail)return;
    int64_t now=now_ms();
    if(now<start||now>=start+IND_FIRST_END)return;
    /* After existing USB launch: no LED-dependent gate, wait or retry. */
    pid_t p=fork();
    if(p==0){indicator_worker(start);_exit(0);}
}
#endif
