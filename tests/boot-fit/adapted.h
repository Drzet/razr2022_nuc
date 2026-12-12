// SPDX-License-Identifier: GPL-2.0-or-later
// Host-only, closed synthetic schema. Never use as a general DT merger.
static const u64 local_header=0x80800000, local_node=0x90800000;
#define SECURE "secure@91200000"
#define LOCAL "local@90800000"
#define RM "/reserved-memory"
static _Alignas(8) u8 scratch[CAP], fault[CAP];

static bool in_bank(u64 a, u64 n)
{
    if (!n || a > UINT64_MAX-n) return false;
    for (int i=0;i<2;i++) {
        struct bank b=bd.bi_dram[i];
        if (a>=b.start && a-b.start<b.size && n<=b.size-(a-b.start))
            return true;
    }
    return false;
}

static bool exact(const void *t, int node, const char *key, const char *value)
{
    int len;
    const char *s=fdt_getprop(t,node,key,&len);
    return s && len==(int)strlen(value)+1 && !memcmp(s,value,len);
}

static bool static_map(const void *t, int node, u64 address)
{
    int len;
    const u8 *reg=fdt_getprop(t,node,"reg",&len);
    return reg && len==16 && get_unaligned_be64(reg)==address &&
           get_unaligned_be64(reg+8)==span && in_bank(address,span) &&
           fdt_getprop(t,node,"no-map",&len) && !len &&
           !fdt_getprop(t,node,"reusable",NULL) && fdtdec_get_is_enabled(t,node);
}

// Input contract: one header range (exact repeats permitted), one static
// no-map child and one explicitly named runtime string. No foreign references.
static bool source_ok(const void *fw)
{
    int p=fdt_path_offset(fw,RM), len;
    if (p<0) return false;
    int n=fdt_first_subnode(fw,p);
    if (n<0 || fdt_address_cells(fw,p)!=2 || fdt_size_cells(fw,p)!=2 ||
        !fdt_getprop(fw,p,"ranges",&len) || len ||
        strcmp(fdt_get_name(fw,n,NULL),SECURE) || fdt_next_subnode(fw,n)>=0 ||
        !static_map(fw,n,nomap) || fdt_num_mem_rsv(fw)<1 ||
        !exact(fw,fdt_path_offset(fw,"/chosen"),"test,runtime","keep"))
        return false;
    for (int i=0;i<fdt_num_mem_rsv(fw);i++) {
        u64 a,s;
        if (fdt_get_mem_rsv(fw,i,&a,&s) || !in_bank(a,s) || a!=rsv || s!=span)
            return false;
    }
    return true;
}

// Only the fixture's known local reservations and exact prior imports are
// supported. Reject all extra ranges, even non-overlapping unknown entries.
static bool compatible_output(const void *t)
{
    int p=fdt_path_offset(t,RM), n, len;
    if (p<0 || fdt_address_cells(t,p)!=2 || fdt_size_cells(t,p)!=2 ||
        !fdt_getprop(t,p,"ranges",&len) || len ||
        !reserved((void *)t,local_header,span) ||
        !static_map(t,fdt_subnode_offset(t,p,LOCAL),local_node)) return false;
    fdt_for_each_subnode(n,t,p) {
        const char *name=fdt_get_name(t,n,NULL);
        if (!strcmp(name,LOCAL)) continue;
        if (strcmp(name,SECURE) || !static_map(t,n,nomap)) return false;
    }
    for (int i=0;i<fdt_num_mem_rsv(t);i++) {
        u64 a,s;
        if (fdt_get_mem_rsv(t,i,&a,&s) || !in_bank(a,s)) return false;
        if ((a==local_header || a==rsv) && s==span) continue;
        if (a!=dest || s!=sizeof(inner)) return false;
    }
    int c=fdt_path_offset(t,"/chosen");
    return c>=0 && (!fdt_getprop(t,c,"test,runtime",NULL) ||
                    exact(t,c,"test,runtime","keep"));
}

// Stage changes away from the destination. Copy only the checked register
// tuple and marker. Resolve node offsets again after structural edits.
static bool transfer(const void *fw, void *t)
{
    if (!source_ok(fw) || !compatible_output(t) || fdt_open_into(t,scratch,CAP))
        return false;
    u64 a,s;
    if (fdt_get_mem_rsv(fw,0,&a,&s) ||
        (!reserved(scratch,a,s) && fdt_add_mem_rsv(scratch,a,s))) return false;
    int p=fdt_path_offset(scratch,RM);
    if (fdt_subnode_offset(scratch,p,SECURE)==-FDT_ERR_NOTFOUND) {
        int n=fdt_add_subnode(scratch,p,SECURE);
        const void *reg=fdt_getprop(fw,fdt_path_offset(fw,RM "/" SECURE),"reg",NULL);
        if (n<0 || fdt_setprop(scratch,n,"reg",reg,16) ||
            fdt_setprop_empty(scratch,n,"no-map")) return false;
    }
    const char *marker=fdt_getprop(fw,fdt_path_offset(fw,"/chosen"),"test,runtime",NULL);
    if (fdt_setprop_string(scratch,fdt_path_offset(scratch,"/chosen"),"test,runtime",marker) ||
        fdt_check_full(scratch,CAP)) return false;
    memcpy(t,scratch,CAP);
    return true;
}

static int place(u64 a, u64 size)
{
    return lmb_alloc_mem(LMB_MEM_ALLOC_ADDR,0,&a,size,LMB_NOOVERWRITE);
}

static int checked_place(u64 a, u64 size)
{
    return in_bank(a,size) ? place(a,size) : -ERANGE;
}

static void rejected_placements(void)
{
    assert(place(rsv+0x1000,0x1000)==-EEXIST);
    assert(place(nomap+0x1000,0x1000)==-EEXIST);
    assert(place(nomap-0x1000,0x2000)==-EEXIST);
    assert(place(local_header,span)==-EEXIST && place(local_node,span)==-EEXIST);
    assert(place(0x88000000,0x1000)==-EINVAL);
    assert(place(0x83fff000,0x2000)==-EINVAL);
}

static void reset_map(void)
{
    alist_uninit(&lmb.available_mem);
    alist_uninit(&lmb.used_mem);
}

static bool handoff_ok(void *t)
{
    int c=fdt_path_offset(t,"/chosen"), len;
    const u8 *reg=fdt_getprop(t,fdt_path_offset(t,"/memory"),"reg",&len);
    const u64 expected[]={0x80000000,0x4000000,0x90000000,0x4000000};
    if (!reg || len!=32) return false;
    for (int i=0;i<4;i++) if (get_unaligned_be64(reg+8*i)!=expected[i]) return false;
    return !fdt_check_full(t,CAP) && !fdt_node_check_compatible(t,0,"test,linux") &&
           !fdt_node_check_compatible(t,fdt_path_offset(t,"/linux-console"),"test,new") &&
           fdt_path_offset(t,"/fw-console")==-FDT_ERR_NOTFOUND &&
           refs(t) && exact(t,c,"bootargs","rdinit=/init") &&
           exact(t,c,"test,runtime","keep") && inner_bounds(t) &&
           fdt_num_mem_rsv(t)==3 && reserved(t,rsv,span) &&
           static_map(t,fdt_path_offset(t,RM "/" SECURE),nomap) &&
           compatible_output(t);
}

static void negative_cases(void)
{
    memcpy(fault,out,CAP);
    for (int i=0;i<3;i++) {
        u64 a,s;
        ok(fdt_get_mem_rsv(fault,i,&a,&s));
        if (a==rsv) { ok(fdt_del_mem_rsv(fault,i)); break; }
    }
    assert(!handoff_ok(fault));
    memcpy(fault,out,CAP);
    ok(fdt_delprop(fault,fdt_path_offset(fault,RM "/" SECURE),"no-map"));
    assert(!handoff_ok(fault) && !transfer(firmware,fault));
    memcpy(fault,out,CAP);
    ok(fdt_add_mem_rsv(fault,nomap-0x1000,span));
    assert(!transfer(firmware,fault));
    memcpy(fault,out,CAP);
    int c=fdt_path_offset(fault,"/chosen");
    ok(fdt_setprop_u32(fault,c,"test,console",7));
    assert(!handoff_ok(fault));
    memcpy(fault,out,CAP);
    ok(fdt_setprop_u64(fault,c,"linux,initrd-end",bound(firmware,"linux,initrd-end")));
    assert(!handoff_ok(fault));
    memcpy(fault,out,CAP);
    ok(fdt_delprop(fault,c,"test,runtime"));
    assert(!handoff_ok(fault));

    // Missing source, exact duplicate, then invalid replacement ranges.
    ok(fdt_open_into(firmware,fault,CAP));
    ok(fdt_del_mem_rsv(fault,0));
    assert(!transfer(fault,out));
    ok(fdt_open_into(firmware,fault,CAP));
    ok(fdt_del_node(fault,fdt_path_offset(fault,RM "/" SECURE)));
    assert(!transfer(fault,out));
    ok(fdt_open_into(firmware,fault,CAP));
    ok(fdt_add_mem_rsv(fault,rsv,span));
    assert(transfer(fault,out) && handoff_ok(out));
    const u64 bad[][2]={{rsv,0},{UINT64_MAX-8,span},{0x88000000,span},
                        {0x83fff000,span},{nomap,span},{dest,span}};
    for (unsigned i=0;i<sizeof(bad)/sizeof(bad[0]);i++) {
        ok(fdt_open_into(firmware,fault,CAP));
        ok(fdt_del_mem_rsv(fault,0));
        ok(fdt_add_mem_rsv(fault,bad[i][0],bad[i][1]));
        assert(!transfer(fault,out) && handoff_ok(out));
    }
    puts("adapted controls: missing exclusions/marker, overlap, invalid ranges, stale reference/bounds rejected");
}

static void local_tree(void)
{
    // New Linux FIT with existing local exclusions, independent of baseline.
    tree(board,false);
    ok(fdt_open_into(board,board,CAP));
    ok(fdt_add_mem_rsv(board,local_header,span));
    int p=add(board,0,"reserved-memory");
    cells(board,p);
    ok(fdt_setprop_empty(board,p,"ranges"));
    int n=add(board,p,LOCAL);
    fdt64_t range[]={cpu_to_fdt64(local_node),cpu_to_fdt64(span)};
    ok(fdt_setprop(board,n,"reg",range,16));
    ok(fdt_setprop_empty(board,n,"no-map"));
    ok(fdt_pack(board));
}

static void *external_control(void)
{
    memset(prevbl_ddr_banks,0,sizeof(prevbl_ddr_banks));
    memset(&bd,0,sizeof(bd));
    memset(invalid,0,CAP);
    void *control=invalid;
    ok(board_fdt_blob_setup(&control));
    assert(control==firmware);
    qcom_configure_bi_dram();
    assert(source_ok(firmware));

    return control;
}

static void handoff_case(void *control, void *fit, size_t extent, size_t protect)
{
    // Check both crossing directions. This separate map is discarded before
    // the positive case, which requires complete containment for every input.
    ok(lmb_setup(true));
    lmb_add_memory();
    assert(checked_place(0x8ffff000,0x2000)==-ERANGE);
    ok(place(0x8ffff000,0x2000));
    reset_map();
    puts("boundary control: upstream accepts hole-to-bank crossing; fixture containment rejects it");

    enforce=true;
    ok(lmb_setup(true));
    lmb_add_memory();
    requests=0;
    lmb_reserve_common(control);
    assert(requests==3 && lmb.used_mem.count==2);
    assert(lmb_is_reserved_flags(rsv,LMB_NOOVERWRITE));
    assert(lmb_is_reserved_flags(nomap,LMB_NOMAP));
    puts("adapted requests: external firmware 2/2; upstream LMB flags verified");

    if (protect) ok(checked_place(bound(control,"linux,initrd-start"),protect));
    assert(fdt_totalsize(fit)==extent);
    ok(fit_check_format(fit,extent));
    int conf=fit_conf_get_node(fit,NULL);
    assert(conf>=0);
    size_t len;
    const void *data=payload(fit,conf,"fdt",&len);
    assert(len==fdt_totalsize(board) && !memcmp(data,board,len));
    memcpy(out,data,len);
    ok(fdt_open_into(out,out,CAP));
    assert(compatible_output(out));
    boot_fdt_add_mem_rsv_regions(out);
    assert(lmb.used_mem.count==4+(protect!=0));
    rejected_placements();
    data=payload(fit,conf,"ramdisk",&len);
    assert(len==sizeof(inner) && !memcmp(data,inner,len));
    ok(checked_place(dest,len));
    assert(place(dest,len)==-EEXIST);
    puts("upstream LMB: both firmware and local exclusions, overlap, hole and bank-end crossing blocked; inner destination accepted once");
    reset_map();

    ok(fdt_chosen(out));
    ok(arch_fixup_fdt(out));
    ok(ft_board_setup(out,&bd));
    assert(transfer(firmware,out));
    ok(fdt_initrd(out,dest,dest+len));
    assert(handoff_ok(out));
    memcpy(fault,out,CAP);
    assert(transfer(firmware,out) && !memcmp(out,fault,CAP));
    puts("adapted handoff: Linux identity, banks, local references, both exclusion sets, runtime marker and inner bounds OK; repeat byte-identical");

    // Fresh LMB using only the final tree for reservations.
    ok(lmb_setup(true));
    lmb_add_memory();
    assert(scan(out)==3 && lmb.used_mem.count==5);
    rejected_placements();
    assert(place(dest,len)==-EEXIST);
    reset_map();
    enforce=false;
    puts("final tree replay: all four exclusions and inner initrd protected");
    negative_cases();
}

static void adapted_case(void)
{
    local_tree();
    memset(outer,0xa5,PREFIX);
    bundle(outer+PREFIX);
    tree(firmware,true);
    handoff_case(external_control(),outer+PREFIX,fdt_totalsize(outer+PREFIX),0);
}
