// SPDX-License-Identifier: GPL-2.0-or-later
// Native host adapters only. All addresses below are synthetic.
#include <assert.h>
#include <stdio.h>
#include <errno.h>
#include <libfdt.h>
typedef uint64_t u64, phys_addr_t, phys_size_t;
typedef uint32_t u32;
typedef int32_t s32;
typedef uint8_t u8;
#define CONFIG_NR_DRAM_BANKS 24
#define MEMORY_BANKS_MAX CONFIG_NR_DRAM_BANKS
#define CONFIG_OF_LIBFDT 1
#define opt_OF_LIBFDT 1
#define lmb_reserve_uboot_region() ((void)0)
#define min(a,b) ((a)<(b)?(a):(b))
#define max(a,b) ((a)>(b)?(a):(b))
#define debug(...) ((void)0)
#define log_debug debug
#define log_err printf
#define panic(...) abort()
#define __weak
#define __maybe_unused
#define IS_ENABLED(x) 0
#define CONFIG_IS_ENABLED(x) opt_##x
enum {opt_FIT_FULL_CHECK=1, opt_FIT_SIGNATURE=0, opt_OF_TRANSLATE=0};
#define IMAGE_ENABLE_TIMESTAMP 1
#define IMAGE_SIZE_INVAL (~0UL)
#define tools_build() 1
#define fit_get_debug debug
#define fit_find_config_node(x) (-1)
#define fdt_check_no_at(x,y) (-1)
#define fdt_translate_address(...) 0
#define PLAIN_VERSION "host-probe"
#define env_get(x) NULL
#define fdt_fixup_stdout(...) 0
#define fdt_kaslrseed(...) ((void)0)
#define board_rng_seed(...) (-1)
#define abuf_data(x) NULL
#define abuf_size(x) 0
#define abuf_uninit(x) ((void)0)
struct abuf { int unused; };
struct fdt_resource { u64 start, end; };
struct bank { u64 start, size; } prevbl_ddr_banks[24];
struct bd_info { struct bank bi_dram[24]; } bd;
static struct { struct bd_info *bd; u64 ram_base, ram_size, ram_top; } state={&bd}, *gd=&state;
enum { QCOM_BOOT_SOURCE_ANDROID, QCOM_BOOT_SOURCE_XBL } qcom_boot_source;
#define qcom_psci_fixup(x) ((void)0)
#define get_prev_bl_fdt_addr() firmware
static u64 get_unaligned_be64(const void *p)
{
    fdt64_t x;
    memcpy(&x,p,8);
    return fdt64_to_cpu(x);
}
static void put_unaligned_be64(u64 v, void *p)
{
    fdt64_t x=cpu_to_fdt64(v);
    memcpy(p,&x,8);
}

enum { CAP=16384, PREFIX=512 };
#ifdef ADAPTED
typedef uint16_t u16;
#define BIT(n) (1U<<(n))
#define ALIGN_DOWN(x,a) ((x)&~((a)-1))
#define fallthrough __attribute__((fallthrough))
#define opt_EFI_LOADER 0
#define opt_LMB_ARCH_MEM_MAP 0
#define efi_map_update_notify(...) (-1)
#define lmb_arch_add_memory() abort()
#include <allocator.h>
static bool enforce;
#else
enum { LMB_NOOVERWRITE=4, LMB_NOMAP=2, LMB_MEM_ALLOC_ADDR=0 };
#endif
static _Alignas(8) u8 firmware[CAP], board[CAP], out[CAP], outer[CAP+PREFIX], invalid[CAP];
static const u64 rsv=0x81200000, nomap=0x91200000, span=0x2000;
static const u64 base=0x82000000, dest=0x92000000;
static const char inner[]="only-inner-initrd";
static int requests;
// Baseline only observes requests. The second case forwards them to upstream.
static long observe_request(int mode, int align, u64 *addr, u64 size, u32 flags)
{
    if (*addr==rsv && size==span && flags==LMB_NOOVERWRITE) requests |= 1;
    if (*addr==nomap && size==span && flags==LMB_NOMAP) requests |= 2;
#ifdef ADAPTED
    if (enforce)
        return lmb_alloc_mem(mode,align,addr,size,flags);
#endif
    return 0;
}
#define lmb_alloc_mem observe_request
#include <upstream.h>
#undef lmb_alloc_mem

#define ok(x) assert((x)==0)
#define strprop(t,n,k,v) ok(fdt_setprop_string(t,n,k,v))
static int add(void *t, int parent, const char *name)
{
    int n=fdt_add_subnode(t,parent,name);
    assert(n>=0);
    return n;
}
static void cells(void *t, int n)
{
    ok(fdt_setprop_u32(t,n,"#address-cells",2));
    ok(fdt_setprop_u32(t,n,"#size-cells",2));
}
static void build_tree(void *t, bool fw, u64 end)
{
    ok(fdt_create_empty_tree(t,CAP));
    cells(t,0);
    strprop(t,0,"compatible",fw?"test,firmware":"test,linux");
    int n=add(t,0,"memory@80000000");
    strprop(t,n,"device_type","memory");
    // Reverse input order. Linux has only an empty placeholder.
    fdt64_t banks[]={cpu_to_fdt64(fw?0x90000000:0x80000000),
                     cpu_to_fdt64(fw?0x4000000:0),
                     cpu_to_fdt64(0x80000000),cpu_to_fdt64(0x4000000)};
    ok(fdt_setprop(t,n,"reg",banks,fw?32:16));
    n=add(t,0,fw?"fw-console":"linux-console");
    strprop(t,n,"compatible",fw?"test,old":"test,new");
    ok(fdt_setprop_u32(t,n,"phandle",fw?7:42));
    n=add(t,0,"chosen");
    strprop(t,n,"stdout-path",fw?"/fw-console":"/linux-console");
    ok(fdt_setprop_u32(t,n,"test,console",fw?7:42));
    strprop(t,n,"bootargs",fw?"stock":"rdinit=/init");
    if (fw) {
        strprop(t,n,"test,runtime","keep");
        ok(fdt_setprop_u64(t,n,"linux,initrd-start",base));
        ok(fdt_setprop_u64(t,n,"linux,initrd-end",end));
        ok(fdt_add_mem_rsv(t,rsv,span));
        n=add(t,0,"reserved-memory");
        cells(t,n);
        ok(fdt_setprop_empty(t,n,"ranges"));
        n=add(t,n,"secure@91200000");
        fdt64_t range[]={cpu_to_fdt64(nomap),cpu_to_fdt64(span)};
        ok(fdt_setprop(t,n,"reg",range,16));
        ok(fdt_setprop_empty(t,n,"no-map"));
    }
    ok(fdt_pack(t));
}
static void tree(void *t, bool fw)
{
    build_tree(t,fw,fw ? base+PREFIX+fdt_totalsize(outer+PREFIX) : 0);
}
static void image(void *t, const char *name, const char *type, const void *data, int len)
{
    int n=add(t,fdt_path_offset(t,"/images"),name);
    strprop(t,n,"description",name);
    strprop(t,n,"type",type);
    strprop(t,n,"arch","arm64");
    strprop(t,n,"compression","none");
    ok(fdt_setprop(t,n,"data",data,len));
}
// Inline subimages like test/py/tests/test_fit.py. No executable payload.
static void bundle(void *t)
{

    ok(fdt_create_empty_tree(t,CAP));
    strprop(t,0,"description","host fixture");
    ok(fdt_setprop_u32(t,0,"timestamp",1));
    add(t,0,"images");
    image(t,"board","flat_dt",board,fdt_totalsize(board));
    image(t,"inner","ramdisk",inner,sizeof(inner));
    image(t,"other","ramdisk","wrong",6);
    int n=add(t,0,"configurations");
    strprop(t,n,"default","normal");
    int conf=add(t,n,"normal");
    strprop(t,conf,"fdt","board");
    strprop(t,conf,"ramdisk","inner");
    conf=add(t,n,"decoy");
    strprop(t,conf,"ramdisk","other");
    ok(fdt_pack(t));
}
static const void *payload(void *fit, int conf, const char *key, size_t *len)
{
    int n=fit_conf_get_prop_node_index(fit,conf,key,0);
    assert(n>=0);
    const void *p=NULL;
    ok(fit_image_get_data(fit,n,&p,len));
    return p;
}
static int scan(void *t)
{
    requests=0;
    boot_fdt_add_mem_rsv_regions(t);
    return requests;
}
static int reserved(void *t,u64 start,u64 length)
{
    for (int i=0;i<fdt_num_mem_rsv(t);i++) {
        u64 a,s;
        ok(fdt_get_mem_rsv(t,i,&a,&s));
        if (a==start && s==length) return 1;
    }
    return 0;
}
static u64 bound(void *t,const char *name)
{
    int len;
    const void *p=fdt_getprop(t,fdt_path_offset(t,"/chosen"),name,&len);
    assert(p && len==8);
    return get_unaligned_be64(p);
}
static bool inner_bounds(void *t)
{
    return bound(t,"linux,initrd-start")==dest &&
           bound(t,"linux,initrd-end")==dest+sizeof(inner) &&
           reserved(t,dest,sizeof(inner));
}
static bool refs(void *t)
{
    int c=fdt_path_offset(t,"/chosen"), dev=fdt_path_offset(t,"/linux-console");
    const char *path=fdt_getprop(t,c,"stdout-path",NULL);
    const fdt32_t *id=fdt_getprop(t,c,"test,console",NULL);
    return dev>=0 && path && id && fdt_path_offset(t,path)==dev &&
           fdt_node_offset_by_phandle(t,fdt32_to_cpu(*id))==dev;
}
#ifdef ADAPTED
#include "adapted.h"
#endif
#ifdef LOCATE
#include "locate.h"
#endif
int main(void)
{
#ifdef LOCATE
    return location_cases();
#endif
    void *fit=outer+PREFIX;  // Supplied by fixture, no magic search.
    tree(board,false);
    memset(outer,0xa5,PREFIX);
    bundle(fit);
    tree(firmware,true);
    assert(fit_check_format(outer,sizeof(outer))==-ENOEXEC);
    assert(fit_check_format(invalid,CAP)==-ENOEXEC);
    ok(fit_check_format(fit,fdt_totalsize(fit)));
    int conf=fit_conf_get_node(fit,NULL);
    assert(conf>=0 && !strcmp(fdt_get_name(fit,conf,NULL),"normal"));
    size_t len;
    const void *data=payload(fit,conf,"fdt",&len);
    assert(len==fdt_totalsize(board) && !memcmp(data,board,len));
    // Align embedded DTB, then provide writable room for fixups.
    memcpy(out,data,len);
    ok(fdt_open_into(out,out,CAP));
    data=payload(fit,conf,"ramdisk",&len);
    assert(len==sizeof(inner) && !memcmp(data,inner,len));
    puts("upstream FIT: prefix and missing FIT rejected, supplied +512 selects normal/board/inner");

    assert(qcom_parse_memory(board)==-ENODATA);
    void *control=board;
    assert(board_fdt_blob_setup(&control)==-EEXIST && control==board);
    qcom_configure_bi_dram();
    assert(bd.bi_dram[0].start==0x80000000 && bd.bi_dram[1].start==0x90000000);
    requests=0;
    lmb_reserve_common(control);
    assert(requests==0);
    printf("internal control: RAM fallback succeeds, firmware exclusions requested: 0/2\n");

    memset(prevbl_ddr_banks,0,sizeof(prevbl_ddr_banks));
    memset(&bd,0,sizeof(bd));
    control=invalid;
    ok(board_fdt_blob_setup(&control));
    assert(control==firmware);
    qcom_configure_bi_dram();
    requests=0;
    lmb_reserve_common(control);
    assert(requests==3 && reserved(control,rsv,span));
    puts("external control: firmware exclusions requested: 2/2 (LMB spy)");
    assert(scan(out)==0);
    ok(fdt_chosen(out));
    ok(arch_fixup_fdt(out));
    ok(ft_board_setup(out,&bd));
    // Simulated relocation to dest. Upstream writes supplied bounds.
    ok(fdt_initrd(out,dest,dest+len));
    ok(fdt_check_full(out,CAP));
    ok(fdt_node_check_compatible(out,0,"test,linux"));
    ok(fdt_node_check_compatible(out,fdt_path_offset(out,"/linux-console"),"test,new"));
    assert(fdt_path_offset(out,"/fw-console")==-FDT_ERR_NOTFOUND);
    int size;
    const u8 *reg=fdt_getprop(out,fdt_path_offset(out,"/memory"),"reg",&size);
    assert(reg && size==32);
    const u64 expected[]={0x80000000,0x4000000,0x90000000,0x4000000};
    for (int i=0;i<4;i++) assert(get_unaligned_be64(reg+8*i)==expected[i]);
    int c=fdt_path_offset(out,"/chosen");
    assert(refs(out) && !strcmp(fdt_getprop(out,c,"bootargs",NULL),"rdinit=/init"));
    assert(inner_bounds(out));
    puts("handoff: Linux device, two exact banks and hole, local references and supplied inner bounds OK");
    assert(!reserved(out,rsv,span) && scan(out)==0);
    assert(fdt_path_offset(out,"/reserved-memory/secure@91200000")==-FDT_ERR_NOTFOUND);
    assert(!strcmp(fdt_getprop(firmware,fdt_path_offset(firmware,"/chosen"),"test,runtime",NULL),"keep"));
    assert(!fdt_getprop(out,c,"test,runtime",NULL));
    puts("observed gap: firmware reservation, no-map and chosen marker absent (expected failure)");

    // Independent fault controls on disposable copies.
    memcpy(invalid,firmware,CAP);
    ok(fdt_del_mem_rsv(invalid,0));
    assert(scan(invalid)==2 && !reserved(invalid,rsv,span));
    memcpy(invalid,out,CAP);
    ok(fdt_setprop_u32(invalid,c,"test,console",7));
    assert(!refs(invalid));
    memcpy(invalid,out,CAP);
    ok(fdt_initrd(invalid,bound(firmware,"linux,initrd-start"),bound(firmware,"linux,initrd-end")));
    assert(!inner_bounds(invalid));
    puts("controls: upstream rejects zero RAM; oracle catches lost reservation, stale phandle and outer bounds");
#ifdef ADAPTED
    adapted_case();
#endif
    return 0;
}
