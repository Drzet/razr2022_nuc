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
	#ifdef N1_REASON_TEST
	if (argc==2 && !strcmp(argv[1],"--reason-selftest")) {
		assert(sizeof(struct oneli_fdt_report)==16);
		for (u64 status=0;status<=12;status++)
			for (u64 reason=0;reason<=16;reason++)
				assert(oneli_reason_code(status,reason)==
				       (status==9?(reason>=1 && reason<=12?reason:13):0));
		assert(oneli_reason_code(9,~0ULL)==13);
		enum oneli_fdt_reason reason=ONELI_REASON_NONE;
		assert(unsupported(&reason,ONELI_REASON_DDR_KEYS)==ONELI_UNSUPPORTED);
		assert(unsupported(&reason,ONELI_REASON_RAMOOPS_LAYOUT)==ONELI_UNSUPPORTED);
		assert(reason==ONELI_REASON_DDR_KEYS);
		puts("PASS v1 status size, reason normalization and first-wins");
		return 0;
	}
	assert(argc==13 || argc==14);
#else
	assert(argc==13);
#endif
	size_t tn=read_file(argv[1],board,sizeof(board));
	size_t sn=read_file(argv[2],source,sizeof(source));
	assert(!fdt_check_full(board,tn));
	memcpy(before,source,sizeof(source));
	struct placement p={
		.image={num(argv[6]),num(argv[7])},
		.source={num(argv[8]),num(argv[9])},
		.limit=1ULL<<48,.cma_align=2ULL<<20,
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
	#ifdef N1_REASON_TEST
	if (argc==14) {
		u64 code=oneli_reason_code(r.status,r.reason);
		if (code!=num(argv[13])) {
			fprintf(stderr,"reason=%llu expected=%s\n",
				(unsigned long long)code,argv[13]);
			return 1;
		}
		assert(r.status==ONELI_UNSUPPORTED || r.reason==ONELI_REASON_NONE);
		printf("reason=%llu ",(unsigned long long)code);
	}
#endif
	assert((r.status==ONELI_CHOSEN)==(r.site>=1 && r.site<=14));
	assert(oneli_site_code(r.status,r.valid,r.site)==r.site);
	/* Re-enter with invalid bounds after any prior result: no stale site. */
	struct result reset=adapt((struct input){board,tn},(struct input){source,extent},
		(struct buffer){out,os},(struct buffer){scratch,ss},NULL);
	assert(reset.status==ONELI_BOUNDS && !reset.valid && reset.site==0);
	for (u64 status=0;status<=13;status++)
		for (u64 valid=0;valid<=2;valid++)
			for (u64 site=0;site<=16;site++)
				assert(oneli_site_code(status,valid,site)==
					(status==6 && valid==1 && site>=1 && site<=14?site:0));
	assert(oneli_site_code(6,1,~0ULL)==0);
	printf("site=%u status=%u valid=%u\n",r.site,r.status,r.valid);
	return 0;
}
