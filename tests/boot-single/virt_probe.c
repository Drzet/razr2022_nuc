// SPDX-License-Identifier: GPL-2.0-or-later
/* Changed-profile controls using the actual Round 37 PI transaction. */
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include "oneli-fdt-test.h"

enum { CAP = 112*1024, TRACE = 64 };
static _Alignas(8) u8 board[CAP], source[CAP], fallback[CAP], out[CAP], scratch[CAP];
static u8 copy[CAP];

static size_t read_tree(const char *file, u8 *buf)
{
    FILE *f = fopen(file, "rb");
    assert(f);
    size_t n = fread(buf, 1, CAP, f);
    assert(n < CAP && feof(f) && !fclose(f));
    assert(!fdt_check_full(buf, n));
    return n;
}
static bool filled(const u8 *p, size_t n, u8 v)
{
    while (n--) if (*p++ != v) return false;
    return true;
}
int main(int argc, char **argv)
{
    assert(argc == 8);
    size_t tn = read_tree(argv[1], board), sn = read_tree(argv[2], source);
    size_t fn = read_tree(argv[3], fallback);
    assert(sn == FDT_TEST_BYTES && fn != sn);
    struct placement p = {
        .image = {strtoull(argv[5], NULL, 0), strtoull(argv[6], NULL, 0)},
        .source = {strtoull(argv[7], NULL, 0), PAGE},
    };
    struct input t = {board, tn}, s = {source, sn}, f = {fallback, fn};
    struct buffer o = {out, CAP-TRACE}, w = {scratch, CAP};
    memcpy(copy, source, CAP);
    memset(out, 0xa5, CAP);
    memset(scratch, 0x5a, CAP);
    assert(select_fdt(t, s, o, w, &p) == (unsigned long)out);
    size_t n = fdt_totalsize(out);
    assert(!fdt_check_full(out, n) && filled(out+n, CAP-n, 0xa5));
    assert(filled(scratch, CAP, 0) && !memcmp(copy, source, CAP));
    assert(exact(out, CH, BOOT, VIRT_BOOT_ONE) && target(out, ADSP, CH, REF));
    FILE *output = fopen(argv[4], "wb");
    assert(output && fwrite(out, 1, n, output) == n && !fclose(output));

    memset(out, 0xa5, CAP);
    memcpy(copy, fallback, CAP);
    assert(select_fdt(t, f, o, w, &p) == (unsigned long)fallback);
    assert(!memcmp(copy, fallback, CAP) && filled(out, CAP, 0xa5));
    memcpy(copy, source, CAP);
    struct placement bad = p;
    bad.source = p.image;
    assert(select_fdt(t, s, o, w, &bad) == (unsigned long)source);
    assert(select_fdt(t, (struct input){source, sn-1}, o, w, &p) == (unsigned long)source);
    assert(select_fdt(t, s, (struct buffer){out, tn}, w, &p) == (unsigned long)source);
    assert(select_fdt(t, s, o, (struct buffer){scratch, tn}, &p) == (unsigned long)source);
    assert(!memcmp(copy, source, CAP) && filled(out, CAP, 0xa5));
    puts("PASS profile: publication, valid-tree fallback, four rejection controls");
    return 0;
}
