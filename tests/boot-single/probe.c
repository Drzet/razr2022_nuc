// SPDX-License-Identifier: GPL-2.0-or-later
#include <assert.h>
#include <stdio.h>
#ifndef ROUND36_ADAPTER_H
#include "adapter.h"
#endif

enum { CAP=112*1024, SMALL=16384 };
static _Alignas(8) u8 board[CAP], fw[SMALL], out[CAP+16], work[CAP+16];
static u8 original[CAP], source[SMALL];
static size_t dt_size, fw_size;
static unsigned failures, allocations;
static const char *args="console=tty0 test=one";

static int node(const char *path)
{
    int n=fdt_path_offset(fw,path);
    assert(n>=0);
    return n;
}
static void add(const char *parent,const char *name)
{
    assert(fdt_add_subnode(fw,node(parent),name)>=0);
}
static void number(const char *path,const char *key,u64 value)
{
    assert(!fdt_setprop_u64(fw,node(path),key,value));
}
static void str(const char *path,const char *key,const char *s)
{
    assert(!fdt_setprop_string(fw,node(path),key,s));
}
static void cell(const char *path,const char *key,uint32_t value)
{
    assert(!fdt_setprop_u32(fw,node(path),key,value));
}
static void tuple(const char *path,const char *key,u64 a,u64 n)
{
    fdt64_t pair[]={cpu_to_fdt64(a),cpu_to_fdt64(n)};
    assert(!fdt_setprop(fw,node(path),key,pair,sizeof(pair)));
}
static void banks(const char *path,const char *key,u64 a,u64 n,u64 b,u64 l)
{
    fdt64_t data[]={cpu_to_fdt64(a),cpu_to_fdt64(n),cpu_to_fdt64(b),cpu_to_fdt64(l)};
    assert(!fdt_setprop(fw,node(path),key,data,sizeof(data)));
}

static void fixture(void)
{
    memset(fw,0,sizeof(fw));
    assert(!fdt_create_empty_tree(fw,sizeof(fw)));
    assert(!fdt_add_mem_rsv(fw,HEADER_ADDR,BLOCK));
    add("/","memory");
    add("/","chosen");
    add("/","vendor-only");
    str("/vendor-only","compatible","test,discard");
    add("/","reserved-memory");
    cell("/","#address-cells",2);
    cell("/","#size-cells",2);
    cell(RM,"#address-cells",2);
    cell(RM,"#size-cells",2);
    assert(!fdt_setprop_empty(fw,node(RM),"ranges"));
    str("/memory","device_type","memory");
    banks("/memory","reg",0x80000000,0x70000000,0x100000000,0x10000000);
    banks(CH,LIMIT,0x80000000,0x6f000000,0x100000000,0x8000000);
    number(CH,START,0x100200000);
    number(CH,END,0x100400000);
    str(CH,BOOT,args);
    number(CH,SEED,UINT64_C(0x87654321abcd1234)); // synthetic only
    add(RM,"adsp_region@85700000");
    tuple(FW_ADSP,"reg",0x85700000,0x2800000);
    assert(!fdt_setprop_empty(fw,node(FW_ADSP),"no-map"));
    cell(FW_ADSP,"phandle",0x96);
    cell(CH,REF,0x96);
    add(RM,"secure@a1200000");
    tuple(SEC,"reg",0xa1200000,0x200000);
    assert(!fdt_setprop_empty(fw,node(SEC),"no-map"));
    add(RM,"fixed@a1400000");
    tuple(FIX,"reg",0xa1400000,0x100000);
    add(RM,"test-pool");
    number(POOL,"size",BLOCK);
    number(POOL,"alignment",BLOCK);
    tuple(POOL,WINDOW,0x100000000,4*BLOCK);
}
static void finish(void)
{
    assert(!fdt_pack(fw));
    fw_size=fdt_totalsize(fw);
}

static bool fill(const u8 *p,size_t n,u8 x)
{
    while (n--) if (*p++!=x) return false;
    return true;
}

#define TEMPLATE (struct input){board,dt_size}
#define FW (struct input){fw,fw_size}
#define OUT (struct buffer){out+8,CAP}
#define TMP (struct buffer){work+8,CAP}
static struct result run(enum error expected, struct input t,struct input f,
                         struct buffer o,struct buffer w)
{
    memcpy(source,fw,sizeof(fw));
    memset(out,0xa5,sizeof(out));
    memset(work,0xcc,sizeof(work));
    struct result r=adapt(t,f,o,w);
    if (r.error!=expected) fprintf(stderr,"case %u: got %d expected %d\n",failures,r.error,expected);
    assert(r.error==expected && !memcmp(original,board,sizeof(board)) && !memcmp(source,fw,sizeof(fw)));
    assert(fill(out,8,0xa5) && fill(out+8+r.bytes,sizeof(out)-8-r.bytes,0xa5));
    assert(fill(work,8,0xcc) && fill(work+8+CAP,8,0xcc));
    if (expected) {
        assert(!r.tree && !r.bytes && !allocations);
        failures++;
    } else assert(r.tree==o.p && r.bytes<=o.n && !fdt_check_full(r.tree,r.bytes));
    if (expected!=BOUNDS && expected!=FORMAT) {
        assert(fill(w.p,w.n,0) && fill(work+8+w.n,CAP-w.n,0xcc));
    }
    return r;
}

#define BAD(code, ...) do { fixture(); __VA_ARGS__; finish(); run(code,TEMPLATE,FW,OUT,TMP); } while (0)
static void controls(void)
{
    fixture(); finish();
    run(BOUNDS,TEMPLATE,(struct input){fw,12},OUT,TMP);
    run(FORMAT,(struct input){board,dt_size-1},FW,OUT,TMP);
    run(FORMAT,TEMPLATE,(struct input){fw,fw_size-1},OUT,TMP);
    run(BOUNDS,TEMPLATE,FW,(struct buffer){out+9,CAP},TMP);
    run(BOUNDS,TEMPLATE,FW,OUT,(struct buffer){out+16,CAP-8});
    run(BOUNDS,TEMPLATE,FW,(struct buffer){board+8,8192},TMP);
    run(BOUNDS,TEMPLATE,FW,OUT,(struct buffer){fw+8,4096});
    run(BOUNDS,TEMPLATE,TEMPLATE,OUT,TMP);
    run(BOUNDS,TEMPLATE,FW,OUT,(struct buffer){work+8,SIZE_MAX});
    run(SPACE,TEMPLATE,FW,(struct buffer){out+8,dt_size},TMP);
    run(SPACE,TEMPLATE,FW,OUT,(struct buffer){work+8,dt_size+64});
    fw[0]^=1;
    run(FORMAT,TEMPLATE,FW,OUT,TMP);
    fixture(); finish();
    fdt_set_off_dt_struct(fw,UINT32_MAX-3);
    run(FORMAT,TEMPLATE,FW,OUT,TMP);
    fixture(); finish();
    fdt32_st(fw+fdt_off_dt_struct(fw),0x77777777);
    run(FORMAT,TEMPLATE,FW,OUT,TMP);
    BAD(RANGE,banks("/memory","reg",0x80000000,0x90000000,0x100000000,0x10000000));
    BAD(RANGE,banks("/memory","reg",0x80000000,0x70000000,UINT64_MAX-4095,8192));
    BAD(RANGE,banks(CH,LIMIT,0x80000000,0x70000000,0xf0000000,0x8000000));
    BAD(RANGE,number(CH,END,0x100100000));
    BAD(RANGE,number(CH,END,0x100200001));
    BAD(RANGE,number(CH,START,0xf8000000));
    BAD(RANGE,number(CH,END,0x100800000));
    BAD(RANGE,number(CH,START,0x85700000);number(CH,END,0x85900000));
    BAD(RANGE,tuple(SEC,"reg",0x91200000,0x200000)); // Round 15 address conflicts with MPSS
    BAD(RANGE,tuple(SEC,"reg",0xa1200000,0x400000));
    BAD(RANGE,tuple(FIX,"reg",0xa1400000,0x60000000));
    BAD(SCHEMA,add(RM,"unknown"));
    BAD(SCHEMA,assert(!fdt_add_mem_rsv(fw,0x82000000,4096)));
    BAD(SCHEMA,assert(!fdt_setprop_empty(fw,node(SEC),"reusable")));
    BAD(SCHEMA,str(POOL,"compatible","test,unsupported"));
    BAD(SCHEMA,cell(RM,"#address-cells",1));
    BAD(SCHEMA,number(POOL,"alignment",4096));
    BAD(SCHEMA,str(CH,BOOT,"mem=32M"));
    BAD(SCHEMA,cell(CH,SEED,1));
    BAD(SCHEMA,number(CH,SEED,0));
    BAD(REFERENCE,cell(CH,REF,0xb4));
    BAD(REFERENCE,cell(CH,REF,0xdead));
    BAD(REFERENCE,tuple(FW_ADSP,"reg",0x85800000,0x2800000));
    BAD(REFERENCE,cell(FW_ADSP,"phandle",0x97));
    BAD(EXCLUDED,tuple(POOL,WINDOW,HEADER_ADDR,BLOCK));
    BAD(EXCLUDED,tuple(POOL,WINDOW,0x100200000,BLOCK));
    printf("rejected=%u allocations_before_success=%u\n",failures,allocations);
}

// Simplified top-down placement against the actual staged DT. A disabled
// mirror is the counterfactual, showing the hazard of header-only protection.
static u64 simulate(const void *tree, bool mirror)
{
    const u8 *v=get(tree,POOL,WINDOW,16);
    assert(v);
    struct region w=pair(v);
    for (u64 left=w.size;left;left-=BLOCK) {
        u64 a=w.start+left-BLOCK;
        bool free=true;
        int n,len;
        fdt_for_each_subnode(n,tree,fdt_path_offset(tree,RM)) {
            if (!mirror && n==fdt_path_offset(tree,MIRROR)) continue;
            const u8 *reg=fdt_getprop(tree,n,"reg",&len);
            if (!reg) continue;
            assert(len==16);
            struct region r=pair(reg);
            if (r.start<a+BLOCK && a<r.start+r.size) free=false;
        }
        if (a<be64(get(tree,CH,END,8)) && be64(get(tree,CH,START,8))<a+BLOCK) free=false;
        if (free) return a;
    }
    return 0;
}

static bool consume(void *tree)
{
    int len;
    void *s=fdt_getprop_w(tree,fdt_path_offset(tree,CH),SEED,&len);
    assert(s && len==8);
    if (!be64(s)) return false;
    assert(!memcmp(s,get(fw,CH,SEED,8),8));
    memset(s,0,8);
    return true;
}

static void success(const char *filename)
{
    fixture(); finish();
    struct result r=run(OK,TEMPLATE,FW,OUT,TMP);
    void *early=r.tree;
    assert(exact(early,CH,BOOT,args) && consume(early));
    const void *late=r.tree;
    assert(late==early && exact(late,CH,BOOT,args) && !consume(r.tree));
    assert(target(late,ADSP,CH,REF) && !memcmp(source,fw,sizeof(fw)));
    assert(fdt_node_offset_by_phandle(late,0x96)==fdt_path_offset(late,SPI));
    // Deliberately transplant the vendor ID into a throwaway copy. It
    // resolves successfully, but to a pin state. Identity must still fail.
    memcpy(work+8,late,r.bytes);
    assert(!fdt_setprop_inplace_u32(work+8,fdt_path_offset(work+8,CH),REF,0x96));
    assert(!target(work+8,ADSP,CH,REF));
    memset(work+8,0,CAP);
    assert(!fdt_check_full(late,r.bytes));
    assert(simulate(late,false)==HEADER_ADDR);
    u64 address=simulate(late,true);
    assert(address==0x100400000);
    allocations++;
    printf("template=%zu firmware=%zu output=%zu capacity=%d scratch=%d pool=%#llx seed_consumptions=1\n",
           dt_size,fw_size,r.bytes,CAP,CAP,(unsigned long long)address);
    FILE *f=fopen(filename,"wb");
    assert(f && fwrite(late,1,r.bytes,f)==r.bytes && !fclose(f));
}

int main(int argc,char **argv)
{
    assert(argc==4);
    FILE *f=fopen(argv[1],"rb");
    assert(f);
    dt_size=fread(board,1,CAP,f);
    assert(feof(f) && !fclose(f));
    memcpy(original,board,CAP);
    controls();
    success(argv[2]);
    args="console=tty0 test=two";
    success(argv[3]);
    return 0;
}
