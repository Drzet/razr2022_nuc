/* SPDX-License-Identifier: GPL-2.0-only */
/* Read-only live OF and platform-bus observer. Included by init.c. */
#define USB_ADDRESS UINT64_C(0xa600000)
enum { PROP_MAX = 4096, MAX_DEPTH = 64, MAX_SCAN = 65536, SAMPLE_GAP_MS = 3000 };
enum layout { NO_LAYOUT, STOCK_LAYOUT, INTEGRATED_LAYOUT };
enum binding { MISSING, UNBOUND, BOUND };
enum kind { WRAPPER, CHILD, INTEGRATED, KINDS };
struct identity { dev_t dev; ino_t ino; };
struct node {
    bool found, enabled;
    struct identity id, parent, device, driver;
    enum binding binding;
};
struct snapshot { struct node nodes[KINDS]; enum layout layout; };
struct scan { uint64_t mount; unsigned entries; struct snapshot snapshot; };
struct ancestor { int fd; const struct ancestor *parent; };

static bool same_id(struct identity a, struct identity b)
{ return a.dev == b.dev && a.ino == b.ino; }
static bool identity(int fd, struct identity *out)
{
    struct stat s;
    if (fstat(fd, &s) || !S_ISDIR(s.st_mode)) return false;
    *out = (struct identity){s.st_dev, s.st_ino}; return true;
}
static int checked_dir(int parent, const char *name, uint64_t id, bool follow)
{
    int fd = openat(parent, name, DIR_FLAGS | (follow ? 0 : O_NOFOLLOW));
    if (fd < 0) return -1;
    if (!verified_sysfs(fd, id)) { close(fd); errno = EIO; return -1; }
    return fd;
}
/* -1 error, 0 absent, 1 complete value. Read to EOF, never trust st_size. */
static int property(int fd, const char *name, uint64_t id, unsigned char *buf, size_t *len)
{
    int p = openat(fd, name, O_RDONLY | O_CLOEXEC | O_NOFOLLOW | O_NONBLOCK);
    if (p < 0) return errno == ENOENT ? 0 : -1;
    struct stat st;
    if (!verified_sysfs(p,id) || fstat(p,&st) || !S_ISREG(st.st_mode)) { close(p); return -1; }
    *len = 0;
    for (;;) {
        ssize_t n = read(p, buf + *len, PROP_MAX + 1 - *len);
        if (n < 0 || (n > 0 && *len + (size_t)n > PROP_MAX)) { close(p); return -1; }
        if (!n) break;
        *len += (size_t)n;
    }
    return close(p) ? -1 : 1;
}
static uint32_t be32(const unsigned char *p)
{ return (uint32_t)p[0]<<24 | (uint32_t)p[1]<<16 | (uint32_t)p[2]<<8 | p[3]; }
static uint64_t cells(const unsigned char *p, unsigned n)
{
    uint64_t a = 0;
    while (n--) { a = (a<<32) | be32(p); p+=4; }
    return a;
}
static int cell_count(int fd, const char *name, uint64_t id, unsigned def)
{
    unsigned char b[PROP_MAX+1]; size_t n;
    int r=property(fd,name,id,b,&n);
    if (!r) return (int)def;
    if (r<0 || n!=4 || be32(b)>4) return -1;
    return (int)be32(b);
}
/* Compare complete ordered compatible lists, while detecting relevant tokens
 * in unexpected lists. Empty tokens and missing final NUL are invalid. */
static int compatible(const unsigned char *b, size_t n, bool *relevant)
{
    static const char w[]="qcom,dwc-usb3-msm";
    static const char c[]="snps,dwc3";
    static const char i[]="qcom,sm8450-dwc3\0qcom,snps-dwc3";
    *relevant=false;
    if (!n || b[n-1]) return -2;
    for(size_t p=0;p<n;) {
        size_t l=strlen((const char *)b+p);
        if(!l) return -2;
        const char *s=(const char *)b+p;
        if (!strcmp(s,w)||!strcmp(s,c)||!strcmp(s,"qcom,snps-dwc3")||
            !strcmp(s,"qcom,sm8450-dwc3")||!strcmp(s,"qcom,dwc3")||!strcmp(s,"synopsys,dwc3")) *relevant=true;
        p+=l+1;
    }
    if(n==sizeof(w)&&!memcmp(b,w,n)) return WRAPPER;
    if(n==sizeof(c)&&!memcmp(b,c,n)) return CHILD;
    if(n==sizeof(i)&&!memcmp(b,i,n)) return INTEGRATED;
    return -1;
}
/* Availability of every ancestor is included. Only the standard enabled
 * strings and explicitly unavailable standard states are interpreted. */
static int availability(int fd,uint64_t id)
{
    unsigned char b[PROP_MAX+1];size_t n;
    int r=property(fd,"status",id,b,&n);
    if(!r) return 1;
    if(r<0||!n||b[n-1]||strlen((char *)b)+1!=n) return -1;
    if(!strcmp((char *)b,"okay")||!strcmp((char *)b,"ok")) return 1;
    if(!strcmp((char *)b,"disabled")||!strcmp((char *)b,"reserved")||
       !strcmp((char *)b,"fail")||!strncmp((char *)b,"fail-",5)) return 0;
    return -1;
}
/* Simple numeric OF buses (1/2 address and size cells). Empty ranges means
 * identity. Explicit ranges are translated with unique full interval match.
 * Missing/non-numeric/ambiguous mappings are unknown, not an address miss. */
static bool translate(const struct ancestor *bus,uint64_t id,uint64_t *a,uint64_t size)
{
    while(bus && bus->parent) {
        int ac=cell_count(bus->fd,"#address-cells",id,2);
        int sc=cell_count(bus->fd,"#size-cells",id,1);
        int pc=cell_count(bus->parent->fd,"#address-cells",id,2);
        unsigned char b[PROP_MAX+1];size_t n;
        if(ac<1||ac>2||sc<1||sc>2||pc<1||pc>2||property(bus->fd,"ranges",id,b,&n)!=1) return false;
        if(n) {
            size_t stride=(size_t)(ac+pc+sc)*4;
            if(n%stride) return false;
            unsigned matches=0;uint64_t mapped=0;
            for(size_t off=0;off<n;off+=stride) {
                uint64_t child=cells(b+off,ac), parent=cells(b+off+ac*4,pc), len=cells(b+off+(ac+pc)*4,sc);
                if(*a>=child && *a-child<len && size<=len-(*a-child)) {
                    if(parent>UINT64_MAX-(*a-child)) return false;
                    mapped=parent+(*a-child);++matches;
                }
            }
            if(matches!=1) return false;
            *a=mapped;
        }
        if(!size||*a>UINT64_MAX-(size-1)|| (pc==1 && *a+size-1>UINT32_MAX)) return false;
        bus=bus->parent;
    }
    return true;
}
/* Return 1 target, 0 different, -1 unresolved. All tuples validated; only
 * a single tuple beginning at the target is accepted for the known layout. */
static int address(int fd,const struct ancestor *parent,uint64_t id,bool relevant)
{
    if(!parent) return relevant?-1:0;
    unsigned char b[PROP_MAX+1];size_t n;
    int r=property(fd,"reg",id,b,&n);
    if(r!=1) return relevant||r<0?-1:0;
    int ac=cell_count(parent->fd,"#address-cells",id,2), sc=cell_count(parent->fd,"#size-cells",id,1);
    if(ac<1||ac>2||sc<1||sc>2||!n||n%((ac+sc)*4)) return relevant?-1:0;
    size_t stride=(size_t)(ac+sc)*4; unsigned hits=0;
    for(size_t p=0;p<n;p+=stride) {
        uint64_t a=cells(b+p,ac),size=cells(b+p+ac*4,sc),raw=a;
        if(!size||a>UINT64_MAX-(size-1)||!translate(parent,id,&a,size)) {
            if(relevant||raw==USB_ADDRESS) return -1;
            continue;
        }
        if(a==USB_ADDRESS) ++hits;
    }
    if(hits && (hits!=1 || n!=stride)) return -1;
    return hits?1:0;
}

static bool walk(int fd,const struct ancestor *parent,unsigned depth,struct scan *s)
{
    if(depth>MAX_DEPTH || ++s->entries>MAX_SCAN) return false;
    struct ancestor here={fd,parent};
    unsigned char b[PROP_MAX+1];size_t n;
    int r=property(fd,"compatible",s->mount,b,&n);
    if(r<0) return false;
    if(r==1) {
        bool relevant;int k=compatible(b,n,&relevant);
        if(k==-2) return false;
        int a=address(fd,parent,s->mount,relevant);
        if(a<0) return false;
        if(a==1) {
            if(k<0||s->snapshot.nodes[k].found) return false;
            struct node *node=&s->snapshot.nodes[k];
            if(!parent||!identity(fd,&node->id)||!identity(parent->fd,&node->parent)) return false;
            /* Only status on a selected USB node or its ancestors affects
             * availability. Validate the entire chain even if disabled. */
            bool enabled=true;
            for(const struct ancestor *a=&here;a;a=a->parent) {
                int avail=availability(a->fd,s->mount);
                if(avail<0) return false;
                if(!avail) enabled=false;
            }
            node->found=true;node->enabled=enabled;
        }
    }
    int copy=checked_dir(fd,".",s->mount,false);
    if(copy<0) return false;
    DIR *d=fdopendir(copy);
    if(!d){close(copy);return false;}
    bool ok=true;
    for(;;) {
        errno=0;struct dirent *e=readdir(d);
        if(!e){if(errno)ok=false;break;}
        if(dot(e->d_name))continue;
        if(++s->entries>MAX_SCAN){ok=false;break;}
        struct stat st;
        if(fstatat(fd,e->d_name,&st,AT_SYMLINK_NOFOLLOW)){ok=false;break;}
        if(S_ISREG(st.st_mode))continue;
        if(!S_ISDIR(st.st_mode)){ok=false;break;}
        int child=checked_dir(fd,e->d_name,s->mount,false);
        if(child<0){ok=false;break;}
        ok=walk(child,&here,depth+1,s);close(child);
        if(!ok)break;
    }
    if(closedir(d))ok=false;
    return ok;
}

/* Resolve a sysfs link to a directory identity, distinguishing absent link
 * from a dangling link or a non-link. */
static int resolved(int fd,const char *name,uint64_t id,struct identity *out)
{
    struct stat before,after;
    if(fstatat(fd,name,&before,AT_SYMLINK_NOFOLLOW))return errno==ENOENT?0:-1;
    if(!S_ISLNK(before.st_mode))return -1;
    int target=checked_dir(fd,name,id,true);
    if(target<0)return -1;
    bool ok=identity(target,out)&&!fstatat(fd,name,&after,AT_SYMLINK_NOFOLLOW)&&
        S_ISLNK(after.st_mode)&&before.st_dev==after.st_dev&&before.st_ino==after.st_ino;
    close(target);return ok?1:-1;
}
/* Absent of_node is normal for non-OF platform devices; require a readable
 * uevent without OF_ metadata before treating such a device as unrelated. */
static bool non_of(int fd,uint64_t id)
{
    unsigned char b[PROP_MAX+1];size_t n;
    if(property(fd,"uevent",id,b,&n)!=1||memchr(b,0,n))return false;
    bool alias=false;
    for(size_t p=0;p<n;){
        size_t end=p;while(end<n&&b[end]!='\n')++end;
        if(end==n||end==p||!memchr(b+p,'=',end-p))return false;
        if(end-p>=3&&!memcmp(b+p,"OF_",3))return false;
        if(end-p>18&&!memcmp(b+p,"MODALIAS=platform:",18))alias=true;
        p=end+1;
    }
    return alias;
}
static bool platform_scan(int platform,struct scan *s)
{
    static const char *const names[KINDS]={"dwc3-qcom-legacy","dwc3","dwc3-qcom"};
    int devices=checked_dir(platform,"devices",s->mount,false), drivers=-1;
    if(devices<0)return false;
    drivers=checked_dir(platform,"drivers",s->mount,false);
    if(drivers<0){close(devices);return false;}
    DIR *d=fdopendir(devices);
    if(!d){close(devices);close(drivers);return false;}
    bool ok=true;
    for(;;){
        errno=0;struct dirent *e=readdir(d);
        if(!e){if(errno)ok=false;break;}
        if(dot(e->d_name))continue;
        if(++s->entries>MAX_SCAN){ok=false;break;}
        struct identity dev,of,drv,expected;
        if(resolved(devices,e->d_name,s->mount,&dev)!=1){ok=false;break;}
        int fd=checked_dir(devices,e->d_name,s->mount,true);
        if(fd<0){ok=false;break;}
        struct identity actual;
        if(!identity(fd,&actual)||!same_id(actual,dev)){close(fd);ok=false;break;}
        int ofr=resolved(fd,"of_node",s->mount,&of);
        if(ofr<0 || (!ofr&&!non_of(fd,s->mount))){close(fd);ok=false;break;}
        if(ofr==1)for(unsigned k=0;k<KINDS;++k){
            struct node *node=&s->snapshot.nodes[k];
            if(!node->found||!same_id(node->id,of))continue;
            if(node->binding!=MISSING){ok=false;break;}
            node->device=dev;node->binding=UNBOUND;
            int dr=resolved(fd,"driver",s->mount,&drv);
            if(dr<0){ok=false;break;}
            if(dr==1){
                int df=checked_dir(drivers,names[k],s->mount,false);
                if(df<0){ok=false;break;}
                ok=identity(df,&expected)&&same_id(drv,expected);close(df);
                if(!ok)break;
                node->binding=BOUND;node->driver=drv;
            }
        }
        close(fd);if(!ok)break;
    }
    if(closedir(d))ok=false;
    close(drivers);return ok;
}
static enum result decide(const struct snapshot *s)
{
    const struct node *w=&s->nodes[WRAPPER],*c=&s->nodes[CHILD],*i=&s->nodes[INTEGRATED];
    if(s->layout==STOCK_LAYOUT){
        if(!w->enabled||!c->enabled)return w->binding==BOUND||c->binding==BOUND?TREE_CONFLICT:DISABLED;
        if(w->binding==BOUND&&c->binding==BOUND)return DRIVER_BOUND;
        if(w->binding==BOUND||c->binding==BOUND)return TREE_CONFLICT;
        return STOCK_UNBOUND;
    }
    if(s->layout==INTEGRATED_LAYOUT){
        if(!i->enabled)return i->binding==BOUND?TREE_CONFLICT:DISABLED;
        return i->binding==BOUND?DRIVER_BOUND:INTEGRATED_UNBOUND;
    }
    return TREE_CONFLICT;
}
static int chain(int root,uint64_t id,const char *const *names,size_t count)
{
    int fd=checked_dir(root,".",id,false);
    for(size_t i=0;fd>=0&&i<count;++i){int next=checked_dir(fd,names[i],id,false);close(fd);fd=next;}
    return fd;
}
static enum result snapshot(int sys,uint64_t id,struct snapshot *out)
{
    static const char *const of[]={"firmware","devicetree","base"}, *const bus[]={"bus","platform"};
    struct scan s={.mount=id};
    int base=chain(sys,id,of,3);
    if(base<0)return EXPORT_FAILED;
    bool ok=walk(base,NULL,0,&s);close(base);
    if(!ok)return TREE_CONFLICT;
    struct node *w=&s.snapshot.nodes[WRAPPER],*c=&s.snapshot.nodes[CHILD],*i=&s.snapshot.nodes[INTEGRATED];
    if(w->found&&c->found&&!i->found&&same_id(w->id,c->parent))s.snapshot.layout=STOCK_LAYOUT;
    else if(i->found&&!w->found&&!c->found)s.snapshot.layout=INTEGRATED_LAYOUT;
    else return TREE_CONFLICT;
    int platform=chain(sys,id,bus,2);
    if(platform<0)return EXPORT_FAILED;
    ok=platform_scan(platform,&s);close(platform);
    if(!ok)return BINDING_ERROR;
    *out=s.snapshot;return decide(out);
}
static bool same_snapshot(const struct snapshot *a,const struct snapshot *b)
{
    if(a->layout!=b->layout)return false;
    for(unsigned k=0;k<KINDS;++k){
        const struct node *x=&a->nodes[k],*y=&b->nodes[k];
        if(x->found!=y->found||x->enabled!=y->enabled||x->binding!=y->binding||
           !same_id(x->id,y->id)||!same_id(x->parent,y->parent)||
           !same_id(x->device,y->device)||!same_id(x->driver,y->driver))return false;
    }
    return true;
}
static enum result observe_tree(int sys,uint64_t id)
{
    struct snapshot a,b;
    enum result r=snapshot(sys,id,&a);
    if(r<DISABLED||r>DRIVER_BOUND)return r;
    int64_t after=now_ms();
    if(after<0||!until_ms(after+SAMPLE_GAP_MS))return CLOCK_FAILED;
    int64_t before=now_ms();
    if(before<after+SAMPLE_GAP_MS)return CLOCK_FAILED;
    enum result next=snapshot(sys,id,&b);
    if(next!=r)return UNSTABLE;
    return same_snapshot(&a,&b)?r:UNSTABLE;
}
