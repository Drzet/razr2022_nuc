/* SPDX-License-Identifier: GPL-2.0-only */
/* Separate descriptor-only backend. Never run in host fixtures. */
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
/* Exact retained kernel include/uapi/linux/magic.h, blob 66a91c8b. */
#define DESC_CONFIGFS_MAGIC 0x62656570L
#include <sys/syscall.h>
#include "../n1-descriptor/digest.h"
#define DESC_G DESC_CFG "/usb_gadget/oneli_witness"
#define DESC_C DESC_G "/configs/c.1"
#define DESC_F DESC_G "/functions/acm.witness"
#define DESC_L DESC_C "/acm.witness"
#define DESC_S DESC_G "/strings/0x409"
struct descriptor_context {
    uint64_t rid,sid,cid;
    char udc[128],controller[PATH_MAX];
    unsigned char module_bytes[3][90752];
    bool pinned,mountpoint,mounted,gadget,strings,config,function,linked,bind_attempt;
};
static bool desc_read_fd(int fd,unsigned char *buf,size_t cap,size_t *len)
{
    size_t n=0;
    while(n<cap){
        ssize_t z=read(fd,buf+n,cap-n);
        if(z<0)return false;
        if(!z){*len=n;return true;}
        n+=(size_t)z;
    }
    return false; /* no EOF within cap */
}
static bool desc_fs(int fd,long type,uint64_t id,bool ro)
{
    uint64_t got;struct statfs fs;
    return fd>=0&&!fstatfs(fd,&fs)&&fs.f_type==type&&
        (!ro||(fs.f_flags&ST_RDONLY))&&mount_id(fd,&got)&&got==id;
}
static bool desc_read_file(const char *path,long type,uint64_t id,bool ro,
    unsigned char *buf,size_t cap,size_t *len)
{
    int fd=open(path,O_RDONLY|O_CLOEXEC|O_NOFOLLOW|O_NONBLOCK);
    struct stat st;
    bool ok=desc_fs(fd,type,id,ro)&&!fstat(fd,&st)&&S_ISREG(st.st_mode)&&
        desc_read_fd(fd,buf,cap,len);
    if(fd>=0&&close(fd))ok=false;
    return ok;
}
static bool desc_equals(const char *path,long type,uint64_t id,bool ro,
    const void *expected,size_t n)
{
    unsigned char buf[256];size_t got=0;
    return n<sizeof(buf)&&desc_read_file(path,type,id,ro,buf,sizeof(buf),&got)&&
        got==n&&!memcmp(buf,expected,n);
}
static bool desc_path(char *out,size_t cap,const char *a,const char *b)
{
    int n=snprintf(out,cap,"%s/%s",a,b);
    return n>=0&&(size_t)n<cap;
}
static bool desc_name(const char *s)
{
    size_t n=strlen(s);
    if(!n||n>=128||dot(s))return false;
    for(size_t i=0;i<n;i++){
        unsigned char c=(unsigned char)s[i];
        if(!((c>='a'&&c<='z')||(c>='A'&&c<='Z')||(c>='0'&&c<='9')||
             c=='.'||c=='-'||c=='_'))return false;
    }
    return true;
}
static bool desc_sysdir(const char *p,uint64_t sid)
{
    int fd=open(p,DIR_FLAGS|O_NOFOLLOW);
    bool ok=desc_fs(fd,SYSFS_MAGIC,sid,true);
    if(fd>=0&&close(fd))ok=false;
    return ok;
}
/* Only kernel-generated links within the verified RO sysfs are followed.
 * Exact topology and driver check fail closed if actual layout differs. */
static bool desc_udc(struct descriptor_context *c,bool recheck)
{
    int root=open("/",DIR_FLAGS|O_NOFOLLOW),sys=-1,cls=-1,ud=-1;
    struct statfs fs;uint64_t rid,sid;bool ok=false;
    if(root<0||fstatfs(root,&fs)||(fs.f_type!=RAMFS_MAGIC&&fs.f_type!=TMPFS_MAGIC)||
       !mount_id(root,&rid))goto done;
    sys=openat(root,"sys",DIR_FLAGS|O_NOFOLLOW);
    if(sys<0||!mount_id(sys,&sid)||rid==sid||!verified_sysfs(sys,sid))goto done;
    cls=openat(sys,"class",DIR_FLAGS|O_NOFOLLOW);
    if(!verified_sysfs(cls,sid))goto done;
    ud=openat(cls,"udc",DIR_FLAGS|O_NOFOLLOW);
    if(!verified_sysfs(ud,sid))goto done;
    int copy=openat(ud,".",DIR_FLAGS|O_NOFOLLOW);
    if(copy<0)goto done;
    DIR *d=fdopendir(copy);
    if(!d){close(copy);goto done;}
    char name[128]={0};unsigned count=0;bool listok=true;
    for(;;){
        errno=0;struct dirent *e=readdir(d);
        if(!e){if(errno)listok=false;break;}
        if(dot(e->d_name))continue;
        if(++count!=1||!desc_name(e->d_name)){listok=false;break;}
        memcpy(name,e->d_name,strlen(e->d_name)+1);
    }
    if(closedir(d)||!listok||count!=1)goto done;
    char p[PATH_MAX],resolved[PATH_MAX],parent[PATH_MAX],of[PATH_MAX],driver[PATH_MAX];
    if(!desc_path(p,sizeof(p),"/sys/class/udc",name)||!realpath(p,resolved)||
       strncmp(resolved,"/sys/devices/",13)||!desc_sysdir(resolved,sid))goto done;
    if(!desc_path(p,sizeof(p),resolved,"device")||!realpath(p,parent)||
       strncmp(parent,"/sys/devices/",13)||!desc_sysdir(parent,sid))goto done;
    char expected[PATH_MAX],tmp[PATH_MAX];
    if(!desc_path(tmp,sizeof(tmp),parent,"udc")||
       !desc_path(expected,sizeof(expected),tmp,name)||strcmp(resolved,expected))goto done;
    if(!desc_path(p,sizeof(p),parent,"of_node")||!realpath(p,of)||
       strcmp(of,DESC_OF)||!desc_sysdir(of,sid))goto done;
    if(!desc_path(p,sizeof(p),parent,"driver")||!realpath(p,driver)||
       strcmp(driver,"/sys/bus/platform/drivers/dwc3-qcom")||!desc_sysdir(driver,sid))goto done;
    static const unsigned char reg[]={0,0,0,0,0x0a,0x60,0,0,0,0,0,0,0,0x0f,0xc1,0};
    static const char compat[]="qcom,sm8450-dwc3\0qcom,snps-dwc3";
    if(!desc_equals(DESC_OF "/reg",SYSFS_MAGIC,sid,true,reg,sizeof(reg))||
       !desc_equals(DESC_OF "/compatible",SYSFS_MAGIC,sid,true,compat,sizeof(compat))||
       !desc_equals(DESC_OF "/status",SYSFS_MAGIC,sid,true,"okay",5)||
       !desc_equals(DESC_OF "/dr_mode",SYSFS_MAGIC,sid,true,"peripheral",11)||
       !desc_equals(DESC_OF "/maximum-speed",SYSFS_MAGIC,sid,true,"high-speed",11)||
       !desc_path(p,sizeof(p),resolved,"function")||!desc_equals(p,SYSFS_MAGIC,sid,true,"",0))goto done;
    if(recheck&&(c->rid!=rid||c->sid!=sid||strcmp(c->udc,name)||strcmp(c->controller,parent)))goto done;
    memcpy(c->udc,name,strlen(name)+1);memcpy(c->controller,parent,strlen(parent)+1);
    c->rid=rid;c->sid=sid;ok=true;
done:
    if(ud>=0&&close(ud))ok=false;
    if(cls>=0&&close(cls))ok=false;
    if(sys>=0&&close(sys))ok=false;
    if(root>=0&&close(root))ok=false;
    return ok;
}
static bool desc_modules_check(struct descriptor_context *c)
{
    int root=open("/",DIR_FLAGS|O_NOFOLLOW),dir=-1;
    struct statfs fs;bool ok=false;
    if(root<0||fstatfs(root,&fs)||(fs.f_type!=RAMFS_MAGIC&&fs.f_type!=TMPFS_MAGIC)||
       !desc_fs(root,fs.f_type,c->rid,false))goto done;
    dir=openat(root,DESC_MODULES+1,DIR_FLAGS|O_NOFOLLOW);
    if(!desc_fs(dir,fs.f_type,c->rid,false))goto done;
    int copy=openat(dir,".",DIR_FLAGS|O_NOFOLLOW);
    if(copy<0)goto done;
    DIR *d=fdopendir(copy);
    if(!d){close(copy);goto done;}
    unsigned seen=0;bool listok=true;
    for(;;){
        errno=0;struct dirent *e=readdir(d);
        if(!e){if(errno)listok=false;break;}
        if(dot(e->d_name))continue;
        unsigned i=0;while(i<3&&strcmp(e->d_name,descriptor_modules[i].name))++i;
        if(i==3||(seen&(1u<<i))){listok=false;break;}seen|=1u<<i;
    }
    if(closedir(d)||!listok||seen!=7)goto done;
    for(unsigned i=0;i<3;i++){
        const struct module_pin *pin=&descriptor_modules[i];
        int fd=openat(dir,pin->name,O_RDONLY|O_NOFOLLOW|O_CLOEXEC|O_NONBLOCK);
        struct stat st;size_t n=0;
        /* Hash the same immutable buffer passed to init_module, not a
         * later reopen. A fixed size plus one-byte EOF probe. */
        bool good=desc_fs(fd,fs.f_type,c->rid,false)&&!fstat(fd,&st)&&S_ISREG(st.st_mode)&&
            st.st_size==(off_t)pin->bytes;
        if(good){
            while(n<pin->bytes){
                ssize_t z=read(fd,c->module_bytes[i]+n,pin->bytes-n);
                if(z<=0){good=false;break;}n+=(size_t)z;
            }
            unsigned char extra;
            good=good&&read(fd,&extra,1)==0&&desc_digest(c->module_bytes[i],n,pin);
        }
        if(fd>=0&&close(fd))good=false;
        if(!good)goto done;
    }
    ok=true;
done:
    if(dir>=0&&close(dir))ok=false;
    if(root>=0&&close(root))ok=false;
    return ok;
}
static bool desc_cfgdir(const char *path,uint64_t cid)
{
    int fd=open(path,DIR_FLAGS|O_NOFOLLOW);
    bool ok=desc_fs(fd,DESC_CONFIGFS_MAGIC,cid,false);
    if(fd>=0&&close(fd))ok=false;
    return ok;
}
static bool desc_write(struct descriptor_context *c,const char *path,const char *value)
{
    int fd=open(path,O_WRONLY|O_NOFOLLOW|O_CLOEXEC|O_NONBLOCK);
    struct stat st;size_t n=strlen(value);
    bool ok=desc_fs(fd,DESC_CONFIGFS_MAGIC,c->cid,false)&&!fstat(fd,&st)&&S_ISREG(st.st_mode)&&
        write(fd,value,n)==(ssize_t)n;
    if(fd>=0&&close(fd))ok=false;
    return ok;
}
static bool desc_make(const char *p,bool *owned)
{
    if(mkdir(p,0700))return false;
    *owned=true;return true;
}
static bool desc_remove(const char *p,bool *owned)
{
    if(!*owned)return true;
    if(rmdir(p))return false;
    *owned=false;return true;
}
static bool desc_real_step(void *opaque,enum desc_action a,int64_t start)
{
    struct descriptor_context *c=opaque;
    switch(a){
    case CHECK_UDC:return desc_udc(c,false);
    case CHECK_MODULES:return c->pinned=desc_modules_check(c);
    case LOAD_COMPOSITE:case LOAD_SERIAL:case LOAD_ACM:{
        unsigned i=(unsigned)(a-LOAD_COMPOSITE);
        return c->pinned&&syscall(SYS_init_module,c->module_bytes[i],descriptor_modules[i].bytes,"")==0;
    }
    case MAKE_MOUNTPOINT:return desc_make(DESC_CFG,&c->mountpoint);
    case MOUNT_CONFIG:{
        if(mount("configfs",DESC_CFG,"configfs",MS_NODEV|MS_NOSUID|MS_NOEXEC,NULL))return false;
        c->mounted=true;
        int fd=open(DESC_CFG,DIR_FLAGS|O_NOFOLLOW);
        bool ok=fd>=0&&mount_id(fd,&c->cid)&&c->cid!=c->rid&&desc_fs(fd,DESC_CONFIGFS_MAGIC,c->cid,false);
        if(fd>=0&&close(fd))ok=false;
        return ok;
    }
    case CHECK_EMPTY:{
        int fd=open(DESC_CFG "/usb_gadget",DIR_FLAGS|O_NOFOLLOW);
        bool ok=desc_fs(fd,DESC_CONFIGFS_MAGIC,c->cid,false)&&empty_dir(fd);
        if(fd>=0&&close(fd))ok=false;
        return ok;
    }
    case MAKE_GADGET:return desc_make(DESC_G,&c->gadget);
    case SET_VID:return desc_write(c,DESC_G "/idVendor",DESC_VID "\n");
    case SET_PID:return desc_write(c,DESC_G "/idProduct",DESC_PID "\n");
    case SET_USB:return desc_write(c,DESC_G "/bcdUSB","0x0200\n")&&
        desc_write(c,DESC_G "/max_speed","high-speed\n");
    case SET_DEVICE:return desc_write(c,DESC_G "/bcdDevice","0x0100\n");
    case SET_CLASS:return desc_write(c,DESC_G "/bDeviceClass","0xef\n");
    case SET_SUBCLASS:return desc_write(c,DESC_G "/bDeviceSubClass","0x02\n");
    case SET_PROTOCOL:return desc_write(c,DESC_G "/bDeviceProtocol","0x01\n");
    case MAKE_STRINGS:return desc_make(DESC_S,&c->strings);
    case SET_PRODUCT:return desc_write(c,DESC_S "/product",DESC_PRODUCT "\n");
    case MAKE_CONFIG:return desc_make(DESC_C,&c->config);
    case SET_POWER:return desc_write(c,DESC_C "/MaxPower","2\n");
    case SET_ATTRS:return desc_write(c,DESC_C "/bmAttributes","0x80\n");
    case MAKE_FUNCTION:return desc_make(DESC_F,&c->function);
    case LINK_FUNCTION:
        if(symlink(DESC_F,DESC_L))return false;
        c->linked=true;return true;
    case RECHECK_UDC:return desc_udc(c,true);
    case BIND_UDC:{
        char value[130];int n=snprintf(value,sizeof(value),"%s\n",c->udc);
        if(n<=0||(size_t)n>=sizeof(value))return false;
        c->bind_attempt=true;return desc_write(c,DESC_G "/UDC",value);
    }
    case CHECK_BIND:{
        char value[130];int n=snprintf(value,sizeof(value),"%s\n",c->udc);
        bool good=n>0&&(size_t)n<sizeof(value)&&desc_equals(DESC_G "/UDC",DESC_CONFIGFS_MAGIC,c->cid,false,value,(size_t)n);
        if(good)indicator_bound();
        return good;
    }
    case OBSERVE_UNTIL:return until_ms(start+DESC_SEND_MS);
    case UNBIND_UDC:{
        if(!c->bind_attempt)return true;
        char value[130];int n=snprintf(value,sizeof(value),"%s\n",c->udc);
        if(n<=0||(size_t)n>=sizeof(value))return false;
        if(desc_equals(DESC_G "/UDC",DESC_CONFIGFS_MAGIC,c->cid,false,"\n",1)){
            c->bind_attempt=false;return true;
        }
        if(!desc_equals(DESC_G "/UDC",DESC_CONFIGFS_MAGIC,c->cid,false,value,(size_t)n)||
           !desc_write(c,DESC_G "/UDC","\n")||
           !desc_equals(DESC_G "/UDC",DESC_CONFIGFS_MAGIC,c->cid,false,"\n",1))return false;
        c->bind_attempt=false;return true;
    }
    case UNLINK_FUNCTION:
        if(!c->linked)return true;
        if(unlink(DESC_L))return false;
        c->linked=false;return true;
    case REMOVE_FUNCTION:return desc_remove(DESC_F,&c->function);
    case REMOVE_CONFIG:return desc_remove(DESC_C,&c->config);
    case REMOVE_STRINGS:return desc_remove(DESC_S,&c->strings);
    case REMOVE_GADGET:return desc_remove(DESC_G,&c->gadget);
    case UNMOUNT_CONFIG:
        if(!c->mounted)return true;
        if(!desc_cfgdir(DESC_CFG,c->cid)||umount2(DESC_CFG,0))return false;
        c->mounted=false;return true;
    case REMOVE_MOUNTPOINT:return desc_remove(DESC_CFG,&c->mountpoint);
    default:return false;
    }
}
static int64_t desc_real_clock(void *unused){(void)unused;return now_ms();}
/* Retain full backend in the inspected offline binary even while fixture
 * identity prevents activation; no unwrapped execution is authorized. */
static void __attribute__((used,retain)) descriptor_helper(int64_t start)
{
    static struct descriptor_context context;
    static const struct desc_ops ops={desc_real_step,desc_real_clock};
    descriptor_cycle(&ops,&context,start);
}
static void descriptor_launch(enum result identity,enum result report,int64_t start,int64_t deadline)
{
    if(identity!=SELECTED||report!=SELECTED||deadline!=start+41000)return;
    int64_t now=now_ms();
    if(now<start||now>=start+OBSERVE_MS)return;
    /* No fixture VID/PID can be exposed on real USB. Approval requires a
     * separately reviewed source revision, not a build/runtime option. */
    if(!DESCRIPTOR_LAB_APPROVED)return;
    pid_t child=fork();
    if(child==0){descriptor_helper(start);_exit(0);}
    /* At most one child; no wait/kill/cleanup in the parent. A zombie or
     * blocked helper can remain until reboot or terminal hold. */
}
