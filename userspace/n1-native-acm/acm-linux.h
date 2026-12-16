/* SPDX-License-Identifier: GPL-2.0-only */
/* Included after existing descriptor helper types and checked FS primitives.
 * Only the native selected worker reaches this code. Parent owns recovery. */
#include <sys/mman.h>
#include <sys/sysmacros.h>
#include <sys/klog.h>
#include <termios.h>
#include "stream.h"
#define ACM_NODE "oneli-acm-tty"
#define ACM_MARKER "N1_NATIVE_ACM_SESSION_V1"
static atomic_uint *acm_mail;

static void acm_prepare(void)
{
    void *p=mmap(NULL,sizeof(*acm_mail),PROT_READ|PROT_WRITE,
                 MAP_SHARED|MAP_ANONYMOUS,-1,0);
    if(p!=MAP_FAILED){acm_mail=p;atomic_init(acm_mail,0);}
}
static bool acm_exited(void)
{
    return acm_mail&&atomic_load_explicit(acm_mail,memory_order_acquire);
}
static bool acm_wait(int64_t start)
{
    return acm_wait_recovery(start,now_ms,until_ms,acm_exited);
}
static bool acm_send(int fd,const char *p,size_t n,int64_t end)
{
    return acm_stream_write(fd,p,n,end,now_ms);
}
static bool acm_text(int fd,const char *s,int64_t end)
{
    return acm_send(fd,s,strlen(s),end);
}
static bool acm_output(int fd,const char *label,const char *path,long type,uint64_t mid,bool ro,int64_t end)
{
    unsigned char buf[256];size_t n=0;
    if(!desc_read_file(path,type,mid,ro,buf,sizeof(buf),&n))
        return acm_text(fd,"ERR evidence unavailable\n",end);
    acm_sanitize((char*)buf,n);
    return acm_text(fd,label,end)&&acm_send(fd,(char*)buf,n,end)&&
        (n&&buf[n-1]=='\n'?true:acm_text(fd,"\n",end));
}
static bool acm_identity(int fd,struct descriptor_context *c,int64_t end)
{
    struct utsname u;
    if(uname(&u)||!memchr(u.release,0,sizeof(u.release))||strcmp(u.release,EXPECTED_RELEASE)||
       handset_identity()!=SELECTED||observe_native()!=SELECTED)
        return acm_text(fd,"ERR live native identity not established\n",end);
    return acm_text(fd,"board=motorola,oneli qcom,sm8475\nrelease=",end)&&
        acm_text(fd,u.release,end)&&acm_text(fd,"\n",end)&&
        acm_output(fd,"status=","/sys/firmware/oneli_fdt_status",SYSFS_MAGIC,c->sid,true,end)&&
        acm_output(fd,"reason=","/sys/firmware/oneli_fdt_reason",SYSFS_MAGIC,c->sid,true,end)&&
        acm_output(fd,"site=","/sys/firmware/oneli_fdt_site",SYSFS_MAGIC,c->sid,true,end);
}
static bool acm_binding(int fd,struct descriptor_context *c,int64_t end)
{
    char value[130],path[PATH_MAX],driver[PATH_MAX],of[PATH_MAX];
    int n=snprintf(value,sizeof(value),"%s\n",c->udc);
    if(n<=0||(size_t)n>=sizeof(value)||
       !desc_equals(DESC_G "/UDC",DESC_CONFIGFS_MAGIC,c->cid,false,value,(size_t)n)||
       !desc_path(path,sizeof(path),c->controller,"driver")||!realpath(path,driver)||
       strcmp(driver,"/sys/bus/platform/drivers/dwc3-qcom")||!desc_sysdir(driver,c->sid)||
       !desc_path(path,sizeof(path),c->controller,"of_node")||!realpath(path,of)||
       strcmp(of,DESC_OF)||!desc_sysdir(of,c->sid))
        return acm_text(fd,"ERR controller binding not established\n",end);
    if(!acm_text(fd,"udc=",end)||!acm_text(fd,value,end)||
       !acm_text(fd,"driver=dwc3-qcom\nof_node=" DESC_OF "\n",end))return false;
    char resolved[PATH_MAX],expected[PATH_MAX],tmp[PATH_MAX];
    if(!desc_path(path,sizeof(path),"/sys/class/udc",c->udc)||!realpath(path,resolved)||
       !desc_path(tmp,sizeof(tmp),c->controller,"udc")||
       !desc_path(expected,sizeof(expected),tmp,c->udc)||strcmp(resolved,expected)||
       !desc_sysdir(resolved,c->sid))return acm_text(fd,"ERR UDC link changed\n",end);
    char state[PATH_MAX],function[PATH_MAX];
    if(!desc_path(state,sizeof(state),resolved,"state")||
       !desc_path(function,sizeof(function),resolved,"function"))return false;
    return acm_output(fd,"state=",state,SYSFS_MAGIC,c->sid,true,end)&&
           acm_output(fd,"function=",function,SYSFS_MAGIC,c->sid,true,end);
}
static bool acm_log(int fd,int64_t end)
{
    /* SYSLOG_ACTION_READ_ALL=3 is a non-consuming snapshot, never READ_CLEAR,
     * CLEAR or console-level operations. Bounded tail, local cable only. */
    static char buf[ACM_LOG_MAX];
    int n=klogctl(3,buf,sizeof(buf));
    if(n<0||(size_t)n>sizeof(buf))return acm_text(fd,"ERR kernel log unavailable\n",end);
    acm_sanitize(buf,(size_t)n);
    return acm_text(fd,"BEGIN DMESG (up to 32768 bytes)\n",end)&&
        acm_send(fd,buf,(size_t)n,end)&&acm_text(fd,"\nEND DMESG\n",end);
}
static bool acm_command_reply(int fd,enum acm_command cmd,struct descriptor_context *c,int64_t end)
{
    switch(cmd){
    case ACM_HELP:return acm_text(fd,ACM_MARKER "\nhelp ping uname identity udc dmesg exit\n",end);
    case ACM_PING:return acm_text(fd,"PONG " ACM_MARKER "\n",end);
    case ACM_UNAME:{
        struct utsname u;
        if(uname(&u)||!memchr(u.release,0,sizeof(u.release))||strcmp(u.release,EXPECTED_RELEASE))
            return acm_text(fd,"ERR release mismatch\n",end);
        return acm_text(fd,u.release,end)&&acm_text(fd,"\n",end);
    }
    case ACM_IDENTITY:return acm_identity(fd,c,end);
    case ACM_UDC:return acm_binding(fd,c,end);
    case ACM_DMESG:return acm_log(fd,end);
    case ACM_EXIT:return acm_text(fd,"OK exit; closing ACM and returning via ordinary reboot\n",end);
    case ACM_INVALID:return acm_text(fd,"ERR command; type help\n",end);
    default:return true;
    }
}
/* Use the allocated configfs port_num and its kernel-published dev attribute,
 * never a guessed major/minor or host device number. The temporary char node
 * is created in verified RAM root, opened, then removed immediately. */
static int acm_open(struct descriptor_context *c)
{
    unsigned char buf[32];size_t n=0;unsigned port,maj,min;
    if(!desc_read_file(DESC_F "/port_num",DESC_CONFIGFS_MAGIC,c->cid,false,buf,sizeof(buf),&n)||
       n<2||buf[n-1]!='\n'||!acm_uint(buf,n-1,7,&port))return -1;
    char path[128];int len=snprintf(path,sizeof(path),"/sys/class/tty/ttyGS%u/dev",port);
    if(len<=0||(size_t)len>=sizeof(path)||
       !desc_read_file(path,SYSFS_MAGIC,c->sid,true,buf,sizeof(buf),&n)||!acm_dev(buf,n,&maj,&min))
        return -1;
    dev_t dev=makedev(maj,min);
    int root=open("/",DIR_FLAGS|O_NOFOLLOW),fd=-1;
    struct statfs fs;struct stat before,after;
    if(root<0)return -1;
    if(fstatfs(root,&fs)||(fs.f_type!=RAMFS_MAGIC&&fs.f_type!=TMPFS_MAGIC)||
       !desc_fs(root,fs.f_type,c->rid,false)||
       mknodat(root,ACM_NODE,S_IFCHR|0600,dev))goto done;
    if(!fstatat(root,ACM_NODE,&before,AT_SYMLINK_NOFOLLOW)&&
       S_ISCHR(before.st_mode)&&before.st_rdev==dev){
        fd=openat(root,ACM_NODE,O_RDWR|O_NOCTTY|O_NONBLOCK|O_NOFOLLOW|O_CLOEXEC);
        if(fd>=0&&(fstat(fd,&after)||!S_ISCHR(after.st_mode)||after.st_rdev!=dev||
                   before.st_ino!=after.st_ino||before.st_dev!=after.st_dev)){
            close(fd);fd=-1;
        }
    }
    if(unlinkat(root,ACM_NODE,0)&&fd>=0){close(fd);fd=-1;}
done:
    close(root);
    if(fd>=0){
        struct termios t;
        if(tcgetattr(fd,&t)){close(fd);return -1;}
        cfmakeraw(&t);
        t.c_cflag|=CLOCAL|CREAD;
        t.c_cflag&=~HUPCL;
        t.c_cc[VMIN]=1;t.c_cc[VTIME]=0;
        if(tcsetattr(fd,TCSANOW,&t)){close(fd);return -1;}
    }
    return fd;
}
static bool acm_reply_live(void *ctx,int fd,enum acm_command cmd,int64_t end)
{
    return acm_command_reply(fd,cmd,ctx,end);
}
static bool acm_session(struct descriptor_context *c,int64_t start)
{
    int64_t end=start+ACM_SESSION_MS;
    int fd=acm_open(c);
    if(fd<0)return false;
    bool exited=acm_stream_serve(fd,end,now_ms,until_ms,acm_reply_live,c);
    if(close(fd))exited=false;
    return exited;
}
