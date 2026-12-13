// SPDX-License-Identifier: GPL-2.0-or-later
/* Host-only adapter for exact pinned OF helpers and Linux memblock simulator.
 * Numeric synthetic physical addresses are never dereferenced.
 */
#include "tests/common.h"
#include <linux/cache.h>
#include <linux/errno.h>
#include <string.h>

#define U(x) ((unsigned long long)(x))
#define N(a) (sizeof(a)/sizeof((a)[0]))
#define MiB (1ULL << 20)
#ifndef SMP_CACHE_BYTES
#define SMP_CACHE_BYTES 64 /* unused: all dynamic requests have effective alignment */
#endif

struct fixed { const char *name; phys_addr_t base,size; bool nomap; };
struct pool {
	const char *name;
	phys_addr_t size, declared, start, end;
	bool reusable, def, nomap;
};
#include "round51_inputs.inc"

/* Only the base/size fields used by the original range-selection helper.
 * Successful registration is modeled, not actual CMA registration.
 */
struct reserved_mem { phys_addr_t base,size; };
static struct reserved_mem reserved_mem[14];
static int reserved_mem_count;
static bool inject_setup;
static int reservation_errors, allocation_errors, setup_errors;
static void kmemleak_ignore_phys(phys_addr_t p) { (void)p; }

static phys_addr_t trace_alloc(phys_addr_t size, phys_addr_t align,
			      phys_addr_t start, phys_addr_t end)
{
	phys_addr_t base=memblock_phys_alloc_range(size,align,start,end);
	printf("TRY %d %llx %llx %llx %llx %llx\n",
	       memblock_bottom_up(),U(size),U(align),U(start),U(end),U(base));
	return base;
}

/* Verbatim extracted functions from drivers/of/of_reserved_mem.c.
 * Only redirect the physical allocator call to a tracing wrapper.
 */
#define memblock_phys_alloc_range trace_alloc
#include "round51_of.inc"
#undef memblock_phys_alloc_range

static int protect(const char *kind,const char *name,phys_addr_t base,phys_addr_t size)
{
	int ret=memblock_reserve(base,size);
	printf("%s %s %llx %llx %d\n",kind,name,U(base),U(size),ret);
	if (ret) reservation_errors++;
	return ret;
}

/* Model only the fixed-reg and dynamic-size loops of fdt_scan_reserved_mem.
 * All inputs prevalidated by the fixture generator, no FDT parsing here.
 * Static regions do not populate reserved_mem[] until the later scan.
 * CMA minimum comes from accepted R41 resolved config, not host pageblock.
 */
static int fdt_scan_reserved_mem(void)
{
	for (size_t i=0;i<N(fixed);i++) {
		const struct fixed *f=&fixed[i];
		int ret=early_init_dt_reserve_memory(f->base,f->size,f->nomap);
		printf("FIXED %s %llx %llx %d %d\n",f->name,U(f->base),U(f->size),f->nomap,ret);
		if (ret) reservation_errors++;
	}
	for (size_t i=0;i<N(pools);i++) {
		const struct pool *p=&pools[i];
		phys_addr_t align=p->declared > 2*MiB ? p->declared : 2*MiB;
		phys_addr_t base=0;
		int ret, setup=0, release=0;
		printf("REQUEST %zu %s %llx %llx %llx %llx %llx %d %d %d\n",
		       i,p->name,U(p->size),U(p->declared),U(align),U(p->start),U(p->end),
		       p->reusable,p->def,p->nomap);
		ret=__reserved_mem_alloc_in_range(p->size,align,p->start,p->end,p->nomap,&base);
		if (ret || !base) {
			allocation_errors++;
			setup=1; /* not attempted */
		} else if (inject_setup && i==1) {
			/* Model fdt_init_reserved_mem_node rejecting CMA init and
			 * freeing the reserved span. Not an actual CMA call.
			 */
			setup=-EIO;
			setup_errors++;
			release=memblock_phys_free(base,p->size);
			if (release) reservation_errors++;
		} else {
			reserved_mem[reserved_mem_count++]=(struct reserved_mem){base,p->size};
		}
		printf("RESULT %zu %d %llx %d %d\n",i,ret,U(base),setup,release);
	}
	/* Actual OF scan returns zero even if some individual requests fail. */
	return 0;
}

static void *initial_boot_params=&reserved_mem;
static void fdt_reserve_elfcorehdr(void) {} /* absent in synthetic fixture */
static int fdt_get_mem_rsv(const void *fdt,int n,u64 *base,u64 *size)
{
	assert(fdt==initial_boot_params);
	assert(n==0 || n==1);
	*base=n==0 ? header_base : 0;
	*size=n==0 ? header_size : 0;
	return 0;
}

static int late_header(phys_addr_t base,phys_addr_t size)
{
	return protect("HEADER","late",base,size);
}

/* Execute the original drivers/of/fdt.c ordering function, with mock
 * FDT header iterator and the above modeled OF scan.
 */
#define memblock_reserve late_header
#include "round51_scan.inc"
#undef memblock_reserve

int main(int argc,char **argv)
{
	bool alternate, early;
	if (argc!=4 || (strcmp(argv[1],"competing") && strcmp(argv[1],"alternate")) ||
	    (strcmp(argv[2],"late") && strcmp(argv[2],"early")) ||
	    (strcmp(argv[3],"normal") && strcmp(argv[3],"setup-fail")))
		return 2;
	alternate=!strcmp(argv[1],"alternate");
	early=!strcmp(argv[2],"early");
	inject_setup=!strcmp(argv[3],"setup-fail");
	reset_memblock_regions();
	reset_memblock_attributes();
	for (size_t i=0;i<N(banks);i++) {
		if (i==2 && !alternate) continue;
		int ret=memblock_add(banks[i].base,banks[i].size);
		printf("BANK %llx %llx %d\n",U(banks[i].base),U(banks[i].size),ret);
		if (ret) return 3;
	}
	for (size_t i=0;i<N(placements);i++)
		if (protect("PROTECT",placements[i].name,placements[i].base,placements[i].size))
			return 4;
	if (early && protect("HEADER","early",header_base,header_size))
		return 5;
	early_init_fdt_scan_reserved_mem();
	for (unsigned long i=0;i<memblock.memory.cnt;i++) {
		struct memblock_region *r=&memblock.memory.regions[i];
		printf("MEMORY %llx %llx %d\n",U(r->base),U(r->size),!!(r->flags & MEMBLOCK_NOMAP));
	}
	for (unsigned long i=0;i<memblock.reserved.cnt;i++) {
		struct memblock_region *r=&memblock.reserved.regions[i];
		printf("RESERVED %llx %llx\n",U(r->base),U(r->size));
	}
	printf("END %d %d %d %d\n",reservation_errors,allocation_errors,setup_errors,reserved_mem_count);
	return 0; /* Python oracle decides acceptance, including late overlap. */
}
