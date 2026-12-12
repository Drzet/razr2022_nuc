// SPDX-License-Identifier: GPL-2.0-or-later
// Host-only contract for one known, inline-data FIT. Pin these independently
// of the enclosing stream. Neither the builder nor the DT sets the identity.
#include <openssl/sha.h>
enum { GENERIC_BYTES=1301, WINDOW_LIMIT=16384, MATCH_BUDGET=32 };
static const u8 generic_sha[SHA256_DIGEST_LENGTH]={
    0x93,0x41,0xba,0x7a,0xbc,0xc0,0xe9,0x4c,0x92,0x97,0xf8,0x63,0x28,0x17,0x9c,0x1e,
    0xf1,0x9f,0x3c,0x55,0x12,0xd7,0x8d,0xb1,0xe8,0x61,0xd7,0xae,0x13,0x94,0x83,0x06
};

struct mapping {
    const u8 *bytes;
    u64 address;
    size_t available;
};
struct selection {
    _Alignas(8) u8 bytes[GENERIC_BYTES];
    size_t length, outer_length;
};
enum result { FOUND, BAD_BOUNDS, ABSENT, AMBIGUOUS, LIMIT, BAD_FIT };

// The external control FDT was structurally validated by the caller.
// Require the whole half-open interval to be independently accessible.
static enum result locate_fit(const void *fw, struct mapping map, struct selection *sel)
{
    sel->length=sel->outer_length=0;
    int c=fdt_path_offset(fw,"/chosen"), ls, le;
    if (c<0) return BAD_BOUNDS;
    const void *s=fdt_getprop(fw,c,"linux,initrd-start",&ls);
    const void *e=fdt_getprop(fw,c,"linux,initrd-end",&le);
    if (!s || !e || ls!=8 || le!=8) return BAD_BOUNDS;
    u64 start=get_unaligned_be64(s), end=get_unaligned_be64(e);
    if (!map.bytes || map.available>UINT64_MAX-map.address ||
        end<=start || start<map.address || end-map.address>map.available ||
        end-start>WINDOW_LIMIT || !in_bank(start,end-start)) return BAD_BOUNDS;
    size_t count=end-start;
    if (count<GENERIC_BYTES) return ABSENT;
    const u8 *window=map.bytes+(start-map.address);
    const u8 *match=NULL;
    unsigned attempts=0;
    for (size_t i=0;i<=count-GENERIC_BYTES;i++) {
        // Byte comparison is safe at odd offsets. Never parse candidate
        // headers or trust embedded lengths before matching the whole pin.
        if (memcmp(window+i,"\xd0\x0d\xfe\xed",4)) continue;
        if (++attempts>MATCH_BUDGET) return LIMIT;
        u8 digest[SHA256_DIGEST_LENGTH];
        if (!SHA256(window+i,GENERIC_BYTES,digest)) return BAD_FIT;
        if (memcmp(digest,generic_sha,sizeof(digest))) continue;
        if (match) return AMBIGUOUS;
        match=window+i;
    }
    if (!match) return ABSENT;
    memcpy(sel->bytes,match,GENERIC_BYTES);
    if (fdt_totalsize(sel->bytes)!=GENERIC_BYTES ||
        fit_check_format(sel->bytes,GENERIC_BYTES)) return BAD_FIT;
    sel->length=GENERIC_BYTES;
    sel->outer_length=count;
    return FOUND;
}

// Builder and fault injection below. The reader has no prefix or suffix input.
static _Alignas(8) u8 component[CAP], decoy[CAP], stream[WINDOW_LIMIT];
static struct selection selected;
static const char tail[]="androidboot.fixture=1\n\0\0#BOOTCONFIG\n";

static struct mapping wrap(size_t prefix, size_t suffix, bool misleading)
{
    size_t len=fdt_totalsize(component), total=prefix+len+suffix;
    assert(total<=sizeof(stream));
    memset(stream,0xa5,sizeof(stream));
    if (misleading) {
        size_t tree_len=fdt_totalsize(board);
        assert(prefix>=tree_len+len);
        memcpy(stream,board,tree_len);
        memcpy(stream+tree_len,decoy,len);
    }
    memcpy(stream+prefix,component,len);
    if (suffix>=sizeof(tail)) memcpy(stream+total-sizeof(tail),tail,sizeof(tail));
    build_tree(firmware,true,base+total);
    return (struct mapping){stream,base,total};
}

static void expect(struct mapping map, enum result wanted)
{
    ok(fdt_check_full(firmware,CAP));
    assert(locate_fit(firmware,map,&selected)==wanted);
    if (wanted!=FOUND) assert(!selected.length && !selected.outer_length);
}

static void positive(size_t prefix, size_t suffix, bool misleading)
{
    struct mapping m=wrap(prefix,suffix,misleading);
    void *control=external_control();
    expect(m,FOUND);
    assert(selected.length==fdt_totalsize(component) &&
           selected.outer_length==m.available &&
           !memcmp(selected.bytes,component,selected.length));
    printf("located: prefix=%zu suffix=%zu outer=%zu FIT=%zu\n",
           prefix,suffix,m.available,selected.length);
    // Shared upstream selection and downstream tests check board bytes,
    // inner payload bytes, allocation, chosen bounds and final map replay.
    handoff_case(control,selected.bytes,selected.length,selected.outer_length);
}

static int location_cases(void)
{
    local_tree();
    bundle(component);
    assert(fdt_totalsize(component)==GENERIC_BYTES);
    memcpy(decoy,component,GENERIC_BYTES);
    ok(fdt_setprop_inplace_u32(decoy,0,"timestamp",2));
    ok(fit_check_format(decoy,GENERIC_BYTES));

    positive(0,0,false);
    positive(48,sizeof(tail),false);
    positive(4099,257,true);

    // A valid but differently identified FIT is insufficient.
    struct mapping m=wrap(37,0,false);
    memcpy(stream+37,decoy,GENERIC_BYTES);
    expect(m,ABSENT);
    memset(stream,0,m.available);
    expect(m,ABSENT);
    m=wrap(3,GENERIC_BYTES,false);
    memcpy(stream+3+GENERIC_BYTES,component,GENERIC_BYTES);
    expect(m,AMBIGUOUS);
    m=wrap(5,GENERIC_BYTES,false);
    memcpy(stream+5+GENERIC_BYTES,decoy,GENERIC_BYTES);
    expect(m,FOUND);
    // An identical copy outside the declared end cannot introduce ambiguity.
    memcpy(stream+5+GENERIC_BYTES,component,GENERIC_BYTES);
    build_tree(firmware,true,base+5+GENERIC_BYTES);
    expect(m,FOUND);
    // Likewise exclude a complete duplicate before the declared start.
    build_tree(firmware,true,base+m.available);
    ok(fdt_setprop_inplace_u64(firmware,fdt_path_offset(firmware,"/chosen"),
                               "linux,initrd-start",base+5+GENERIC_BYTES));
    expect(m,FOUND);
    m=wrap(256,0,false);
    for (size_t i=0;i<256;i+=4) memcpy(stream+i,component,4);
    expect(m,LIMIT);

    m=wrap(17,0,false);
    stream[m.available-1]^=1;
    expect(m,ABSENT);
    m=wrap(17,0,false);
    m.available--;
    expect(m,BAD_BOUNDS);
    build_tree(firmware,true,base+m.available);
    expect(m,ABSENT);
    m=wrap(0,0,false);
    build_tree(firmware,true,base+GENERIC_BYTES-1);
    expect(m,ABSENT);
    build_tree(firmware,true,base);
    expect(m,BAD_BOUNDS);
    build_tree(firmware,true,base-1);
    expect(m,BAD_BOUNDS);
    build_tree(firmware,true,UINT64_MAX);
    expect(m,BAD_BOUNDS);
    m=wrap(0,1,false);
    m.address++;
    expect(m,BAD_BOUNDS);
    m=wrap(0,1,false);
    ok(fdt_delprop(firmware,fdt_path_offset(firmware,"/chosen"),"linux,initrd-end"));
    expect(m,BAD_BOUNDS);
    m=wrap(0,1,false);
    ok(fdt_setprop_u32(firmware,fdt_path_offset(firmware,"/chosen"),"linux,initrd-start",base));
    expect(m,BAD_BOUNDS);
    m=wrap(0,1,false);
    ok(fdt_delprop(firmware,fdt_path_offset(firmware,"/chosen"),"linux,initrd-start"));
    expect(m,BAD_BOUNDS);
    m=wrap(0,1,false);
    m.address=0x83ffff00;
    build_tree(firmware,true,m.address+m.available);
    ok(fdt_setprop_inplace_u64(firmware,fdt_path_offset(firmware,"/chosen"),
                               "linux,initrd-start",m.address));
    expect(m,BAD_BOUNDS);
    puts("locator controls OK: decoys, missing, duplicate, excluded tail, budget, corruption, truncation and invalid bounds");
    return 0;
}
