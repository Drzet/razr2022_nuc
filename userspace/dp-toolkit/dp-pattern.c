/* SPDX-License-Identifier: GPL-2.0-only */
#define _GNU_SOURCE
#include <drm.h>
#include <drm_mode.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <fcntl.h>
#include <unistd.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
#include <signal.h>
#include <time.h>
#include <glob.h>

#define MAXOBJ 128
#define MAXMODE 512
#define PTR(p) ((uint64_t)(uintptr_t)(p))
static volatile sig_atomic_t stop;
static void onstop(int sig){(void)sig;stop=1;}
static int better(const struct drm_mode_modeinfo *a,const struct drm_mode_modeinfo *b)
{
    if(!b->hdisplay)return 1;
    int ax=a->hdisplay==1920 && a->vdisplay==1080 && a->vrefresh>=59 && a->vrefresh<=61;
    int bx=b->hdisplay==1920 && b->vdisplay==1080 && b->vrefresh>=59 && b->vrefresh<=61;
    if(ax!=bx)return ax>bx;
    int ap=!!(a->type&DRM_MODE_TYPE_PREFERRED),bp=!!(b->type&DRM_MODE_TYPE_PREFERRED);
    if(ap!=bp)return ap>bp;
    return (unsigned)a->hdisplay*a->vdisplay>(unsigned)b->hdisplay*b->vdisplay;
}
static int connector(int fd,uint32_t id,struct drm_mode_get_connector *c,
                     struct drm_mode_modeinfo *m,uint32_t *e)
{
    uint32_t props[MAXOBJ];uint64_t vals[MAXOBJ];
    for(int retry=0;retry<3;retry++){
        memset(c,0,sizeof(*c));c->connector_id=id;
        /* Explicit probe at start; subsequent request retrieves the advertised list. */
        if(ioctl(fd,DRM_IOCTL_MODE_GETCONNECTOR,c)<0)return -1;
        if(c->count_modes>MAXMODE||c->count_encoders>MAXOBJ||c->count_props>MAXOBJ)return -1;
        unsigned nm=c->count_modes,ne=c->count_encoders,np=c->count_props;
        c->modes_ptr=PTR(m);c->encoders_ptr=PTR(e);
        c->props_ptr=PTR(props);c->prop_values_ptr=PTR(vals);
        if(ioctl(fd,DRM_IOCTL_MODE_GETCONNECTOR,c)<0)return -1;
        if(c->count_modes==nm&&c->count_encoders==ne&&c->count_props==np)return 0;
    }
    return -1;
}
static int run(int fd,unsigned seconds)
{
    uint32_t crtcs[MAXOBJ],conns[MAXOBJ];
    struct drm_mode_card_res r={0};
    if(ioctl(fd,DRM_IOCTL_MODE_GETRESOURCES,&r)<0)return 2;
    if(r.count_crtcs>MAXOBJ||r.count_connectors>MAXOBJ)return 3;
    unsigned nc=r.count_crtcs,nn=r.count_connectors;
    r.crtc_id_ptr=PTR(crtcs);r.connector_id_ptr=PTR(conns);
    /* Ignore FB/encoder lists: request capacities zero. */
    r.count_fbs=r.count_encoders=0;
    if(ioctl(fd,DRM_IOCTL_MODE_GETRESOURCES,&r)<0||r.count_crtcs!=nc||r.count_connectors!=nn)return 3;
    for(unsigned j=0;j<nn;j++){
        struct drm_mode_get_connector c;struct drm_mode_modeinfo modes[MAXMODE],mode={0};
        uint32_t enc[MAXOBJ];
        if(connector(fd,conns[j],&c,modes,enc))continue;
        printf("connector=%u type=%u connection=%u modes=%u\n",c.connector_id,c.connector_type,c.connection,c.count_modes);
        if(c.connector_type!=DRM_MODE_CONNECTOR_DisplayPort||c.connection!=1)continue;
        for(unsigned i=0;i<c.count_modes;i++)
            if(modes[i].hdisplay&&modes[i].vdisplay&&modes[i].hdisplay<=4096&&modes[i].vdisplay<=2160&&
               !(modes[i].flags&DRM_MODE_FLAG_INTERLACE)&&better(&modes[i],&mode))mode=modes[i];
        if(!mode.hdisplay){puts("DP connected, no supported advertised mode");continue;}
        uint32_t crtc=0;
        for(unsigned i=0;i<c.count_encoders&&!crtc;i++){
            struct drm_mode_get_encoder e={.encoder_id=enc[i]};
            if(ioctl(fd,DRM_IOCTL_MODE_GETENCODER,&e))continue;
            for(unsigned k=0;k<nc&&k<32;k++){
                struct drm_mode_crtc old={.crtc_id=crtcs[k]};
                if((e.possible_crtcs&(1u<<k))&&!ioctl(fd,DRM_IOCTL_MODE_GETCRTC,&old)&&!old.mode_valid&&!old.fb_id){
                    crtc=crtcs[k];break;
                }
            }
        }
        if(!crtc){puts("No idle compatible CRTC; refusing to replace existing scanout");continue;}
        struct drm_mode_create_dumb d={.width=mode.hdisplay,.height=mode.vdisplay,.bpp=32};
        if(ioctl(fd,DRM_IOCTL_MODE_CREATE_DUMB,&d)){perror("CREATE_DUMB");return 4;}
        int result=4,active=0;
        struct drm_mode_fb_cmd f={.width=d.width,.height=d.height,.pitch=d.pitch,.bpp=32,.depth=24,.handle=d.handle};
        struct drm_mode_map_dumb map={.handle=d.handle};
        void *p=MAP_FAILED;
        if(d.pitch<d.width*4u||d.size<(uint64_t)d.pitch*d.height||d.size>128u*1024u*1024u)goto done;
        if(ioctl(fd,DRM_IOCTL_MODE_ADDFB,&f)){perror("ADDFB");goto done;}
        if(ioctl(fd,DRM_IOCTL_MODE_MAP_DUMB,&map)){perror("MAP_DUMB");goto done;}
        p=mmap(NULL,d.size,PROT_READ|PROT_WRITE,MAP_SHARED,fd,map.offset);
        if(p==MAP_FAILED){perror("mmap");goto done;}
        static const uint32_t bars[]={0x00ffffff,0x00ffff00,0x0000ffff,0x0000ff00,0x00ff00ff,0x00ff0000,0x000000ff,0};
        for(unsigned y=0;y<d.height;y++){
            uint32_t *row=(uint32_t*)((char*)p+(size_t)y*d.pitch);
            for(unsigned x=0;x<d.width;x++)row[x]=(y<d.height/8||y>=d.height*7/8)?(((x/32+y/32)&1)?0xffffff:0):bars[x*8/d.width];
        }
        uint32_t id=c.connector_id;
        struct drm_mode_crtc set={.set_connectors_ptr=PTR(&id),.count_connectors=1,.crtc_id=crtc,.fb_id=f.fb_id,.mode_valid=1,.mode=mode};
        if(ioctl(fd,DRM_IOCTL_MODE_SETCRTC,&set)){perror("SETCRTC");goto done;}
        active=1;
        struct drm_mode_crtc verify={.crtc_id=crtc};
        if(ioctl(fd,DRM_IOCTL_MODE_GETCRTC,&verify)||!verify.mode_valid||verify.fb_id!=f.fb_id){puts("Scanout readback failed");goto done;}
        printf("MODESET_READBACK_OK %ux%u %u Hz connector=%u crtc=%u; physical visibility unverified\n",mode.hdisplay,mode.vdisplay,mode.vrefresh,id,crtc);fflush(stdout);
        result=0;
        for(unsigned t=0;t<seconds&&!stop;t++){
            sleep(1);
            struct drm_mode_get_connector state={.connector_id=id,.count_modes=1};
            struct drm_mode_modeinfo one;
            state.modes_ptr=PTR(&one);
            if(ioctl(fd,DRM_IOCTL_MODE_GETCONNECTOR,&state)||state.connection!=1){puts("DP disconnected during scanout");result=5;break;}
        }
done:
        if(active){
            struct drm_mode_crtc off={.crtc_id=crtc};
            if(ioctl(fd,DRM_IOCTL_MODE_SETCRTC,&off)){perror("disable CRTC");result=6;}
        }
        if(p!=MAP_FAILED)munmap(p,d.size);
        if(f.fb_id&&ioctl(fd,DRM_IOCTL_MODE_RMFB,&f.fb_id)){perror("RMFB");result=6;}
        struct drm_mode_destroy_dumb destroy={.handle=d.handle};
        if(ioctl(fd,DRM_IOCTL_MODE_DESTROY_DUMB,&destroy)){perror("DESTROY_DUMB");result=6;}
        return result;
    }
    return 2;
}
int main(int argc,char **argv)
{
    unsigned seconds=15;
    if(argc==2&&!strcmp(argv[1],"--selftest")){
        struct drm_mode_modeinfo a={.hdisplay=1920,.vdisplay=1080,.vrefresh=60},b={.hdisplay=3840,.vdisplay=2160,.vrefresh=60,.type=DRM_MODE_TYPE_PREFERRED};
        if(!better(&a,&b)||better(&b,&a))return 1;
        puts("MODE_SELECTION_PASS");return 0;
    }
    if(argc==2){
        char *end;unsigned long n=strtoul(argv[1],&end,10);
        if(*end||n<1||n>60)return 1;
        seconds=(unsigned)n;
    }else if(argc!=1)return 1;
    signal(SIGTERM,onstop);signal(SIGINT,onstop);
    glob_t g={0};
    if(glob("/dev/dri/card[0-9]*",0,NULL,&g)){puts("No DRM card");globfree(&g);return 2;}
    int result=2;
    for(size_t i=0;i<g.gl_pathc&&!stop;i++){
        int fd=open(g.gl_pathv[i],O_RDWR|O_CLOEXEC);
        if(fd<0){perror(g.gl_pathv[i]);continue;}
        printf("DRM card=%s\n",g.gl_pathv[i]);
        result=run(fd,seconds);close(fd);
        if(result!=2)break;
    }
    globfree(&g);return result;
}
