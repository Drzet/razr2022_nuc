/* SPDX-License-Identifier: GPL-2.0-or-later */
#include "contract.h"
#include "oneli-fdt-test.h"

extern u8 _start[], inner[], outer_end[], template[], template_end[];
extern u8 scratch[], output[];

/* Freestanding routines retained from upstream-fdt-loader; no peripheral I/O. */
void *memset(void *p,int c,size_t n){u8 *q=p;while(n--) *q++=c;return p;}
void *memcpy(void *p,const void *s,size_t n){u8 *q=p;const u8 *r=s;while(n--) *q++=*r++;return p;}
void *memmove(void *p,const void *s,size_t n){u8 *q=p;const u8 *r=s;if(q<r){while(n--) *q++=*r++;}else{while(n){n--;q[n]=r[n];}}return p;}
int memcmp(const void *a,const void *b,size_t n){const u8 *p=a,*q=b;while(n--){if(*p!=*q)return (int)*p-*q;p++;q++;}return 0;}
void *memchr(const void *a,int c,size_t n){const u8 *p=a;while(n--){if(*p==(u8)c)return (void*)p;p++;}return 0;}
size_t strlen(const char *s){size_t n=0;while(s[n])n++;return n;}
size_t strnlen(const char *s,size_t n){size_t i=0;while(i<n&&s[i])i++;return i;}
int strcmp(const char *s,const char *t){while(*s&&*s==*t){s++;t++;}return (unsigned char)*s-(unsigned char)*t;}
int strncmp(const char *s,const char *t,size_t n){while(n&&*s&&*s==*t){s++;t++;n--;}return n?(unsigned char)*s-(unsigned char)*t:0;}
char *strrchr(const char*s,int c){const char *r=0;do{if(*s==c)r=s;}while(*s++);return (char*)r;}
char *strchr(const char*s,int c){do{if(*s==c)return (char*)s;}while(*s++);return 0;}

static u64 pa_limit(void)
{
    static const unsigned bits[] = {32,36,40,42,44,48,52};
    u64 mmfr0;
    asm volatile("mrs %0,id_aa64mmfr0_el1":"=r"(mmfr0));
    unsigned i=mmfr0&15;
    if(i>=sizeof(bits)/sizeof(bits[0])) return 0;
    unsigned n=bits[i];
    if(n>KERNEL_PA_BITS) n=KERNEL_PA_BITS;
    return 1ULL<<n;
}

/* Cache is off. Pre-entry CIVAC made these exclusively backed areas clean;
 * invalidate stale lines after noncached writes, not write back old data. */
static bool invalidate_off(void *p,size_t n)
{
    u64 ctr;
    asm volatile("mrs %0,ctr_el0":"=r"(ctr));
    u64 line=4ULL<<((ctr>>16)&15);
    if(!n || line>PAGE || (u64)p>~0ULL-n) return false;
    u64 a=(u64)p&~(line-1), e=(u64)p+n;
    asm volatile("dsb sy":::"memory");
    for(;a<e;a+=line) asm volatile("dc ivac,%0"::"r"(a):"memory");
    asm volatile("dsb sy":::"memory");
    return true;
}

static void discard_output(void)
{
    volatile u8 *v=output;
    for(size_t i=0;i<CAP;i++) v[i]=0;
    (void)invalidate_off(output,CAP);
}

static bool template_clean(size_t n)
{
    size_t bytes;
    if(!valid_tree((struct input){template,n},&bytes)||bytes!=n) return false;
    int ch=absolute_path(template,CH);
    return ch>=0 && !has(template,ch,"rng-seed") &&
           !has(template,ch,"kaslr-seed") &&
           !has(template,ch,"linux,usable-memory-range") &&
           !has(template,ch,"linux,initrd-start") &&
           !has(template,ch,"linux,initrd-end");
}

/* The staged tree must own exactly the permitted live chosen data. The
 * adapter deliberately drops private Motorola metadata; never inspect/log it
 * here. Compare before retiring the old source, then verify zeroed seeds. */
static bool same_prop(const void *a,int an,const void *b,int bn,const char *key)
{
    int al,bl;
    const void *av=prop(a,an,key,&al), *bv=prop(b,bn,key,&bl);
    if(!av||!bv) return !av&&!bv&&al==-FDT_ERR_NOTFOUND&&bl==-FDT_ERR_NOTFOUND;
    return al==bl && !memcmp(av,bv,al);
}
static bool chosen_matches(const void *fw)
{
    int n=absolute_path(fw,CH), dst=absolute_path(output,CH), len;
    bool nokaslr;
    enum oneli_chosen_site site=ONELI_SITE_NONE;
    u64 fs,fe,os,oe;
    const char *args=prop(fw,n,"bootargs",&len);
    if(n<0||dst<0||!bootargs(args,len,&nokaslr,&site)||
       !same_prop(fw,n,output,dst,"bootargs")||
       !same_prop(fw,n,output,dst,"rng-seed")||
       !same_prop(fw,n,output,dst,"linux,usable-memory-range")||
       !number(fw,n,"linux,initrd-start",&fs)||!number(fw,n,"linux,initrd-end",&fe)||
       !number(output,dst,"linux,initrd-start",&os)||!number(output,dst,"linux,initrd-end",&oe)||
       fs!=os||fe!=oe)
        return false;
    return nokaslr?!has(output,dst,"kaslr-seed"):
        same_prop(fw,n,output,dst,"kaslr-seed");
}
static bool seeds_retired(const void *fw)
{
    const char *keys[]={"rng-seed","kaslr-seed"};
    int n=absolute_path(fw,CH);
    if(n<0) return false;
    for(unsigned i=0;i<2;i++) {
        int len;
        const volatile u8 *v=prop(fw,n,keys[i],&len);
        if(!v) {
            if(len!=-FDT_ERR_NOTFOUND) return false;
            continue;
        }
        for(int j=0;j<len;j++) if(v[j]) return false;
    }
    return true;
}

void *phone_select(void *fdt)
{
    u64 limit=pa_limit(), a=(u64)fdt;
    u64 base=(u64)_start, end=(u64)outer_end;
    size_t tn=template_end-template;
    // The separately supplied backing contract is not inferred from FDT
    // contents, a null check, magic, MMU state, or previous boot's iomem.
    if(!limit || base!=LOAD_BASE || end<=base || end>IMAGE_MAX_END ||
       end>limit || FDT_ALLOW_END>limit || !a || (a&(PAGE-1)) ||
       a<FDT_ALLOW_START || a>FDT_ALLOW_END-FDT_BACKING_SIZE)
        return 0;
    // The entire per-pointer ABL allocation was checked before any access.
    if(fdt_magic(fdt)!=FDT_MAGIC) return 0;
    size_t n=fdt_totalsize(fdt);
    if(n<sizeof(struct fdt_header)||n>MAX_DT||n>FDT_BACKING_SIZE)
        return 0;
    struct placement p={.image={base,end},.limit=limit,.cma_align=CMA_ALIGNMENT};
    if(!rounded((struct region){a,a+FDT_BACKING_SIZE},limit,&p.source) ||
       p.source.start<FDT_ALLOW_START || p.source.end>FDT_ALLOW_END ||
       overlap(p.image,p.source) || !template_clean(tn))
        return 0;
    struct result r=adapt((struct input){template,tn},(struct input){fdt,n},
                          (struct buffer){output,CAP},(struct buffer){scratch,CAP},&p);
    if(r.status!=ONELI_SELECTED) return 0;
    struct region prefix={base,(u64)inner};
    size_t outn;
    // Dynamic feasibility was checked against the entire outer Image.
    // The inner kernel only reserves its own footprint; publish the prefix
    // as normal reserved RAM before any Linux dynamic allocation.
    if((u64)output<prefix.start|| (u64)output>prefix.end-CAP ||
       fdt_open_into(output,output,CAP)||!add_span(output,prefix,false)||
       fdt_pack(output)||!valid_tree((struct input){output,CAP},&outn)||!chosen_matches(fdt)||
       !invalidate_off(scratch,CAP)||!invalidate_off(output,CAP)) {
        discard_output();
        return 0;
    }
    // Only now is the output durable and checked. Old source remains a
    // normal reserved range. Writability must be granted by the contract.
    retire_seeds(fdt);
    if(!seeds_retired(fdt)||!invalidate_off(fdt,n)) {
        discard_output();
        return 0;
    }
    return output;
}
