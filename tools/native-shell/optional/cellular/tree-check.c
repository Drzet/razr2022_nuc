// SPDX-License-Identifier: GPL-2.0-only
/* The code of this kernel that joins our device tree with the bootloader's, run on a computer. If it refuses, the phone
 * runs on Motorola's tree and has neither storage nor USB. tree-check OURS.dtb STOCK.dtb [JOINED.dtb] */
#include <stdio.h>
#include <stdlib.h>
#include "oneli-fdt-test.h"

static struct input get(const char *path)
{
	FILE *f = fopen(path, "rb");
	struct input r = { aligned_alloc(4096, MAX_DT), 0 };
	if (!f || !r.p) exit((perror(path), 2));
	r.n = fread((void *)r.p, 1, MAX_DT, f);
	fclose(f);
	return r;
}

int main(int c, char **v)
{
	static const char *const why[] = { "not run", "joined", "bounds", "malformed", "identity", "memory", "chosen",
		"placement: image, ramdisk or the bootloader's tree lies in one of our regions", "reservation: one of our regions overlaps a stock one",
		"stock tree not as expected", "no room for a stock pool", "too large", "our tree: a reserved region without a fixed address, or overlapping" };
	if (c < 3) return 2;
	struct input t = get(v[1]), fw = get(v[2]);
	struct buffer out = { aligned_alloc(4096, CAP), CAP - 16 }, tmp = { aligned_alloc(4096, 1u << 20), META + (512u << 10) };
	/* As on the phone: kernel at 0xa8000000, ramdisk as in the stock tree, the bootloader's tree behind the kernel */
	struct placement p = { { 0xa8000000, 0xac000000 }, { 0xb7000000, 0xb7000000 + ((fw.n + 4095) & ~4095ULL) }, 1ULL << 40, 4ULL << 20 };
	struct result r = adapt(t, fw, out, tmp, &p);
	if (r.status == ONELI_SELECTED && c > 3) { FILE *f = fopen(v[3], "wb"); fwrite(out.p, 1, r.bytes, f); fclose(f); }
	printf("%s %d: %s\n", r.status == ONELI_SELECTED ? "JOINED" : "REFUSED", r.status, why[r.status]);
	(void)retire_seeds; (void)unique_props;
	return r.status != ONELI_SELECTED;
}
