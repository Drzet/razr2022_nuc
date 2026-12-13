// SPDX-License-Identifier: GPL-2.0-or-later
/* Host execution of the exact native PI transaction. Physical addresses
 * are generated fixture inputs, not observations of the handset. */
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include "oneli-fdt-test.h"

static _Alignas(8) u8 board[CAP], source[MAX_DT], before[MAX_DT], expected[MAX_DT];
static _Alignas(8) u8 out[CAP], scratch[CAP];

static size_t read_file(const char *file,u8 *buf,size_t cap)
{
	FILE *f=fopen(file,"rb");
	assert(f);
	size_t n=fread(buf,1,cap,f);
	assert(n<cap && feof(f) && !fclose(f));
	return n;
}
static bool filled(const u8 *p,size_t n,u8 v)
{
	while (n--) if (*p++!=v) return false;
	return true;
}
static u64 num(const char *s)
{
	return strtoull(s,NULL,0);
}
int main(int argc,char **argv)
{
	assert(argc==13);
	size_t tn=read_file(argv[1],board,sizeof(board));
	size_t sn=read_file(argv[2],source,sizeof(source));
	assert(!fdt_check_full(board,tn));
	memcpy(before,source,sizeof(source));
	struct placement p={
		.image={num(argv[6]),num(argv[7])},
		.source={num(argv[8]),num(argv[9])},
		.limit=1ULL<<48,.cma_align=4ULL<<20,
	};
	size_t os=num(argv[10]), ss=num(argv[11]), extent=num(argv[12]);
	assert(os<=sizeof(out) && ss<=sizeof(scratch) && extent<=sn);
	memset(out,0xa5,sizeof(out));
	memset(scratch,0xcc,sizeof(scratch));
	struct result r=adapt((struct input){board,tn},(struct input){source,extent},
		(struct buffer){out,os},(struct buffer){scratch,ss},&p);
	if (r.status!=(enum oneli_fdt_status)num(argv[4]) || r.valid!=(bool)num(argv[5])) {
		fprintf(stderr,"status=%u valid=%u expected=%s/%s\n",r.status,r.valid,argv[4],argv[5]);
		return 1;
	}
	assert(!memcmp(source,before,sizeof(source)));
	if (r.status==ONELI_SELECTED) {
		assert(r.bytes && r.bytes<=os && !fdt_check_full(out,r.bytes));
		assert(filled(out+r.bytes,sizeof(out)-r.bytes,0xa5));
		assert(filled(scratch,ss,0));
		int n=fdt_path_offset(source,CH);
		memcpy(expected,before,sizeof(expected));
		int len;
		const void *v=prop(source,n,"kaslr-seed",&len);
		if (v) memset(expected+((const u8 *)v-source),0,len);
		v=prop(source,n,"rng-seed",&len);
		if (v) memset(expected+((const u8 *)v-source),0,len);
		retire_seeds(source);
		assert(!memcmp(source,expected,sizeof(source)));
		FILE *f=fopen(argv[3],"wb");
		assert(f && fwrite(out,1,r.bytes,f)==r.bytes && !fclose(f));
	} else {
		assert(!r.bytes && filled(out,sizeof(out),0xa5));
		/* If staged at all, wipe; bounds/malformed before stage leave
		 * scratch untouched. Either way source/output are unchanged. */
		assert(filled(scratch,ss,0) || filled(scratch,ss,0xcc));
	}
	printf("status=%u valid=%u\n",r.status,r.valid);
	return 0;
}
