/* SPDX-License-Identifier: GPL-2.0-or-later */
/* Emulator-only proof: uses PL011 diagnostics, never for Oneli hardware. */
#include "oneli-fdt-test.h"
extern u8 _start[], inner[], outer_end[], template[], template_end[];
extern u8 scratch[], output[];
static void puts_q(const char *s) { volatile unsigned *u=(void*)0x09000000; while(*s) { while(u[6] & 32){} *u=(unsigned char)*s++; } }
static void hex_q(u64 v) { for (int j=60;j>=0;j-=4) { char c[2]={"0123456789abcdef"[(v>>j)&15],0}; puts_q(c); } }
static void report_q(const char *s,u64 v){puts_q(s);hex_q(v);puts_q("\r\n");}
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
static void clean(void *p,size_t n){u64 ctr;asm volatile("mrs %0,ctr_el0":"=r"(ctr));u64 line=4ULL<<((ctr>>16)&15);u64 a=(u64)p&~(line-1),e=(u64)p+n;for(;a<e;a+=line)asm volatile("dc cvac,%0"::"r"(a):"memory");asm volatile("dsb sy":::"memory");}
void *shim(void *fdt){
    puts_q("SHIM ENTER\r\n");
    report_q("BASE ",(u64)_start); report_q("FDT ",(u64)fdt);
    // QEMU supplies this memory; firmware backing in a real phone is separate.
    report_q("MAGIC ",fdt_magic(fdt));
    if(!fdt||((u64)fdt&7)||fdt_magic(fdt)!=FDT_MAGIC)return 0;
    size_t n=fdt_totalsize(fdt);
    report_q("FDT SIZE ",n);
    if(n<40||n>MAX_DT)return 0;
    struct placement p={.image={(u64)_start,(u64)outer_end},.limit=1ULL<<48,.cma_align=2ULL<<20};
    if(!rounded((struct region){(u64)fdt,(u64)fdt+n},p.limit,&p.source))return 0;
    puts_q("ADAPT START\r\n");
    struct result r=adapt((struct input){template,template_end-template},(struct input){fdt,n},
                          (struct buffer){output,CAP},(struct buffer){scratch,CAP},&p);
    report_q("STATUS ",r.status);report_q("REASON ",r.reason);report_q("SITE ",r.site);
    if(r.status!=ONELI_SELECTED)return 0;
    // Protect prefix including final FDT ahead of target memblock dynamic pools.
    if(fdt_open_into(output,output,CAP)||!add_span(output,(struct region){(u64)_start,(u64)inner},false)||fdt_pack(output))return 0;
    int fl,ol; const u8 *fseed=fdt_getprop(fdt,absolute_path(fdt,CH),"rng-seed",&fl);
    const u8 *oseed=fdt_getprop(output,absolute_path(output,CH),"rng-seed",&ol);
    if(!fseed||!oseed||fl<=0||ol!=fl||memcmp(fseed,oseed,fl))return 0;
    puts_q("WITNESS SEED TRANSFER PASS\r\n");
    retire_seeds(fdt);
    for(int j=0;j<fl;j++)if(fseed[j])return 0;
    puts_q("WITNESS OLD SEED RETIRED PASS\r\n");
    clean(output,fdt_totalsize(output)); clean(fdt,n);
    report_q("SELECTED ",(u64)output);report_q("INNER ",(u64)inner);
    puts_q("SHIM JUMP\r\n");
    return output;
}
