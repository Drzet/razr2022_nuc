// SPDX-License-Identifier: GPL-2.0-or-later
/*
 * Reuse the Round 36 fixture and controls against the actual PI transaction.
 * The C pointer mapping is simulated. The placement inputs are physical.
 */
#include "oneli-fdt-test.h"
#define ROUND36_ADAPTER_H
#define adapt(t, f, o, w) adapt(t, f, o, w, NULL)
#define main fixture_main
#include "probe.c"
#undef main
#undef adapt

static struct placement placement = {
    .image = { 0xa8000000, 0x2800000 },
    .source = { 0xab000000, PAGE },
};

static unsigned long select_with(size_t mapped, size_t output, size_t scratch)
{
    memset(out, 0xa5, sizeof(out));
    return select_fdt(TEMPLATE, (struct input){ fw, mapped },
                      (struct buffer){ out + 8, output },
                      (struct buffer){ work + 8, scratch }, &placement);
}

static void fallback(size_t mapped, size_t output, size_t scratch)
{
    assert(select_with(mapped, output, scratch) == (unsigned long)fw);
    assert(fill(out, sizeof(out), 0xa5));
    assert(!memcmp(fw, source, sizeof(fw)));
}

static void pointer_cases(void)
{
    fixture();
    finish();
    assert(fw_size == FDT_TEST_BYTES);
    memcpy(source, fw, sizeof(fw));

    fallback(fw_size - 1, CAP, CAP);
    fallback(fw_size, CAP, dt_size);
    fallback(fw_size, dt_size, CAP);

    struct placement saved = placement;
    placement.source.start = placement.image.start;
    fallback(fw_size, CAP, CAP);
    placement = saved;
    placement.image.start = 0x100200000;
    placement.image.size = BLOCK;
    fallback(fw_size, CAP, CAP);
    placement = saved;
    placement.source.start = HEADER_ADDR;
    fallback(fw_size, CAP, CAP);
    placement = saved;
    placement.source.start = 0x100400000;
    fallback(fw_size, CAP, CAP);
    placement = saved;

    fdt_set_totalsize(fw, fw_size + 1);
    memcpy(source, fw, sizeof(fw));
    fallback(fw_size, CAP, CAP);
    fdt_set_totalsize(fw, fw_size);
    memcpy(source, fw, sizeof(fw));

    assert(select_fdt(TEMPLATE, FW, (struct buffer){ fw, CAP }, TMP, &placement) ==
           (unsigned long)fw);
    assert(!memcmp(fw, source, sizeof(fw)));

    unsigned long backing = select_with(fw_size, CAP, CAP);
    assert(backing == (unsigned long)out + 8);
    void *early = (void *)backing;
    assert(consume(early) && exact(early, CH, BOOT, args));
    assert(fill(work + 8, CAP, 0));
    // Model discarding init backing and retaining the pointer through setup.
    memset(work + 8, 0x44, CAP);
    const void *late = (const void *)backing;
    assert(late == early && !be64(get(late, CH, SEED, 8)));
    assert(exact(late, CH, BOOT, args) && target(late, ADSP, CH, REF));
    assert(!fdt_check_full(late, fdt_totalsize(late)));
    assert(!memcmp(fw, source, sizeof(fw)) && !memcmp(board, original, CAP));
    puts("PI selector: 9 fallbacks, 1 publication, backing survives scratch reuse");
}

int main(int argc, char **argv)
{
    assert(argc == 4 || argc == 5);
    fixture_main(4, argv);
    args = "console=tty0 test=one";
    pointer_cases();
    if (argc == 5) {
        fixture();
        finish();
        FILE *f = fopen(argv[4], "wb");
        assert(f && fwrite(fw, 1, fw_size, f) == fw_size && !fclose(f));
    }
    return 0;
}
