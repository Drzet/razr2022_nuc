// SPDX-License-Identifier: GPL-2.0-or-later
/* Host-only derivative of tests/boot-single/site_probe.c.
 * Exact production adapt/valid_tree/retire_seeds from pinned kernel header.
 * Mirrors oneli-fdt-test.c's physical front-end using supplied observations.
 * Never maps physical memory, runs the kernel or writes the source FDT.
 * Inspect mode passes private property bytes to the Python parent's pipe only.
 */
#include <assert.h>
#include <errno.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include "oneli-fdt-test.h"

static _Alignas(8) u8 board[CAP], source[MAX_DT], before[MAX_DT], expected[MAX_DT];
static _Alignas(8) u8 out[CAP], scratch[CAP];

static size_t read_file(const char *path,u8 *buf,size_t cap)
{
	FILE *f=fopen(path,"rb");
	assert(f);
	size_t n=fread(buf,1,cap,f);
	assert(!ferror(f) && (n<cap || fgetc(f)==EOF) && !fclose(f));
	return n;
}
static u64 num(const char *s)
{
	char *end;
	errno=0;
	assert(*s && *s!='-' && *s!='+');
	unsigned long long v=strtoull(s,&end,0);
	assert(!errno && *end=='\0');
	return (u64)v;
}
static bool filled(const u8 *p,size_t n,u8 v)
{
	while (n--) if (*p++!=v) return false;
	return true;
}
static void inspect(size_t n)
{
	size_t total=0;
	if (!valid_tree((struct input){source,n},&total)) {
		puts("{\"valid\":false}");
		return;
	}
	int chosen=absolute_path(source,CH),len=0;
	const u8 *args=prop(source,chosen,"bootargs",&len);
	u64 a=0,b=0;
	bool ir=number(source,chosen,"linux,initrd-start",&a) &&
		number(source,chosen,"linux,initrd-end",&b);
	unsigned meta=0;
	bool shape=chosen>=0 && unique_props(source,chosen,64) &&
		metadata_children(source,chosen,&meta);
	bool keys=shape && metadata_root(source,chosen,&meta);
	enum oneli_chosen_site site=ONELI_SITE_NONE;
	bool nokaslr=false;
	bool grammar=bootargs((const char *)args,len,&nokaslr,&site);
	printf("{\"valid\":true,\"total\":%zu,\"identity\":%s,"
	       "\"metadata_shape\":%s,\"metadata_keys\":%s,"
	       "\"args_grammar\":%s,\"args_site\":%u,\"args_hex\":",
	       total,identity(source)?"true":"false",shape?"true":"false",
	       keys?"true":"false",grammar?"true":"false",(unsigned)site);
	if (args && len>=0) {
		putchar('"');
		for (int i=0;i<len;i++) printf("%02x",args[i]);
		putchar('"');
	} else printf("null");
	printf(",\"initrd_shape\":%s,\"initrd_start\":%" PRIu64
	       ",\"initrd_end\":%" PRIu64 "}\n",ir?"true":"false",a,b);
}
/* Prepare a private model from the supplied stock-derived tree. Only the
 * four loader substitutions below change; no property strings are logged. */
static int prepare(int argc,char **argv)
{
	assert(argc==7);
	size_t sn=read_file(argv[2],source,sizeof(source)), bytes=0;
	assert(valid_tree((struct input){source,sn},&bytes) && bytes==sn);
	assert(!fdt_open_into(source,before,sizeof(before)));
	int n=absolute_path(before,CH);
	assert(n>=0);
	size_t alen=read_file(argv[4],expected,sizeof(expected));
	assert(alen>0 && alen<=2048 && expected[alen-1]==0);
	assert(!fdt_setprop(before,n,"bootargs",expected,alen));
	u8 rng[512];
	for (size_t i=0;i<sizeof(rng);i++) rng[i]=(i*73+19)%256;
	assert(!fdt_setprop(before,n,"rng-seed",rng,sizeof(rng)));
	/* Match the existing endpoint widths. The real loader's widths must
	 * be supplied via the input tree; don't turn a malformed width valid. */
	const char *keys[]={"linux,initrd-start","linux,initrd-end"};
	for (int i=0;i<2;i++) {
		int len;
		assert(prop(before,n,keys[i],&len) && (len==4 || len==8));
		u64 value=num(argv[5+i]);
		if (len==4) {
			assert(value<=0xffffffffULL);
			assert(!fdt_setprop_u32(before,n,keys[i],value));
		} else assert(!fdt_setprop_u64(before,n,keys[i],value));
	}
	assert(!fdt_pack(before));
	assert(valid_tree((struct input){before,fdt_totalsize(before)},&bytes));
	FILE *f=fopen(argv[3],"wb");
	assert(f && fwrite(before,1,bytes,f)==bytes && !fclose(f));
	return 0;
}
int main(int argc,char **argv)
{
	if (argc>1 && !strcmp(argv[1],"prepare")) return prepare(argc,argv);
	if (argc==3 && !strcmp(argv[1],"inspect")) {
		inspect(read_file(argv[2],source,sizeof(source)));
		return 0;
	}
	assert(argc==11 && !strcmp(argv[1],"replay"));
	size_t tn=read_file(argv[2],board,sizeof(board));
	size_t sn=read_file(argv[3],source,sizeof(source)),bytes=0;
	u64 text=num(argv[4]),end=num(argv[5]),fdt=num(argv[6]),mapped=num(argv[7]);
	u64 limit=num(argv[8]),cma=num(argv[9]);
	size_t cap=num(argv[10]);
	assert(cap==CAP-sizeof(struct oneli_fdt_report));
	assert(tn<=sizeof(board) && sn<=sizeof(source) && limit>=MAX_DT);
	memcpy(before,source,sizeof(source));
	memset(out,0xa5,sizeof(out));
	memset(scratch,0xcc,sizeof(scratch));
	u64 status=ONELI_BOUNDS,valid=0,reason=0,site=0;
	size_t selected_bytes=0;
	/* Mirrors production oneli_fdt_test_can_map + select front end.
	 * Python checks capture completeness, exact System.map span and
	 * source-derived mapped_end; do not equate local pointers with PAs.
	 */
	if (fdt && !(fdt%8) && fdt<=limit-MAX_DT &&
	    (fdt<text || fdt>=end) && mapped>=fdt &&
	    mapped-fdt>=sizeof(struct fdt_header)) {
		u64 extent=mapped-fdt;
		if (extent>sn) extent=sn; /* captured bytes only, no fabricated RAM */
		status=ONELI_MALFORMED;
		if (valid_tree((struct input){source,(size_t)extent},&bytes)) {
			valid=1;
			struct placement p={.image={text,end},.limit=limit,.cma_align=cma};
			status=ONELI_PLACEMENT;
			if (rounded((struct region){fdt,fdt+bytes},p.limit,&p.source)) {
				struct result r=adapt((struct input){board,tn},
					(struct input){source,bytes},(struct buffer){out,cap},
					(struct buffer){scratch,sizeof(scratch)},&p);
				status=r.status;
				reason=oneli_reason_code(status,r.reason);
				site=oneli_site_code(status,valid,r.site);
				assert(!memcmp(source,before,sizeof(source)));
				if (status==ONELI_SELECTED) {
					assert(r.bytes && r.bytes<=cap && !fdt_check_full(out,r.bytes));
					assert(filled(out+r.bytes,sizeof(out)-r.bytes,0xa5));
					assert(filled(scratch,sizeof(scratch),0));
					int n=absolute_path(source,CH),m=absolute_path(out,CH),l1,l2;
					const void *v1=prop(source,n,"bootargs",&l1),*v2=prop(out,m,"bootargs",&l2);
					assert(v1 && v2 && l1==l2 && !memcmp(v1,v2,l1));
					u64 a,b,c,d;
					assert(number(source,n,"linux,initrd-start",&a) &&
					       number(source,n,"linux,initrd-end",&b) &&
					       number(out,m,"linux,initrd-start",&c) &&
					       number(out,m,"linux,initrd-end",&d) && a==c && b==d);
					memcpy(expected,before,sizeof(expected));
					const void *v=prop(source,n,"kaslr-seed",&l1);
					if (v) memset(expected+((const u8 *)v-source),0,l1);
					v=prop(source,n,"rng-seed",&l1);
					v2=prop(out,m,"rng-seed",&l2);
					assert(v && v2 && l1==512 && l2==l1 && !memcmp(v,v2,l1));
					memset(expected+((const u8 *)v-source),0,l1);
					retire_seeds(source); /* private in-memory copy only */
					assert(!memcmp(source,expected,sizeof(source)));
					selected_bytes=r.bytes;
				} else {
					assert(!r.bytes && filled(out,sizeof(out),0xa5));
					assert(filled(scratch,sizeof(scratch),0) ||
					       filled(scratch,sizeof(scratch),0xcc));
				}
			}
		}
	}
	if (status!=ONELI_SELECTED) {
		assert(!memcmp(source,before,sizeof(source)));
		assert(filled(out,sizeof(out),0xa5));
	}
	printf("{\"status\":%" PRIu64 ",\"valid\":%" PRIu64 ",\"reason\":%" PRIu64
	       ",\"site\":%" PRIu64 ",\"selected_bytes\":%zu}\n",
	       status,valid,reason,site,selected_bytes);
	return 0;
}
