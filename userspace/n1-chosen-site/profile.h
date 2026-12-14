/* SPDX-License-Identifier: GPL-2.0-only */
/* Reporting-only profile: immutable entry-selected mode, no runtime switch. */
#include "../n1-calibration/core.h"
enum { SITE_MAX = 11 };
_Static_assert(CHOSEN_CONTROL == 0 || CHOSEN_CONTROL == 1, "invalid entry");
static enum result site_records(enum result identity,
    const unsigned char *s,size_t sn,const unsigned char *r,size_t rn,
    const unsigned char *f,size_t fn)
{
    /* Validate selector result BEFORE interpreting the new site as a slot.
     * SYS_UNSAFE is a private transport sentinel for root contradiction. */
    enum result legacy=n1_records(s,sn,r,rn);
    unsigned slot=n1_slot(legacy);
    if(slot<1||slot>14)return BAD_RECORD;
    if(!coherent(identity,legacy))return SYS_UNSAFE;
    if(sn<7||sn>N1_STATUS_MAX||fn>SITE_MAX||fn<sn+2||fn>sn+3||
       f[fn-1]!='\n'||memcmp(s,f,sn-1)||f[sn-1]!=' ')
        return BAD_RECORD;
    if(fn==sn+3&&f[sn]=='0')return BAD_RECORD;
    unsigned site=0;
    for(size_t i=sn;i<fn-1;++i){
        if(f[i]<'0'||f[i]>'9')return BAD_RECORD;
        site=10*site+(unsigned)(f[i]-'0');
    }
    if(parse_status(s,sn)==REJECT_VALID_6){
        if(site<1||site>14)return BAD_RECORD;
        /* A coherent CHOSEN pair implies verified fallback root and R0. */
        return n1_encoded(CHOSEN_CONTROL?1:site);
    }
    if(site!=0)return BAD_RECORD;
    return CHOSEN_CONTROL?SELECTED:BAD_RECORD;
}

static enum result site_observe(enum result identity)
{
    struct utsname u;
    if (uname(&u) || !memchr(u.release, '\0', sizeof(u.release)) ||
        strcmp(u.release, EXPECTED_RELEASE))
        return OTHER_RELEASE;
    int root = open("/", DIR_FLAGS | O_NOFOLLOW), sys = -1;
    uint64_t id;
    if (root < 0) return BAD_RECORD;
    enum result prep = prepare_sys(root, &sys, &id);
    if (close(root) || prep != SELECTED) {
        if (sys >= 0) close(sys);
        return BAD_RECORD;
    }
    int fw = openat(sys, "firmware", DIR_FLAGS | O_NOFOLLOW);
    if (close(sys) || fw < 0) {
        if (fw >= 0) close(fw);
        return BAD_RECORD;
    }
    unsigned char s[N1_STATUS_MAX + 1], r[N1_REASON_MAX + 1], f[SITE_MAX + 1];
    size_t sn = 0, rn = 0, fn = 0;
    bool ok = verified_sysfs(fw, id) &&
        n1_read_record(fw, id, "oneli_fdt_status", s, N1_STATUS_MAX, &sn) &&
        n1_read_record(fw, id, "oneli_fdt_reason", r, N1_REASON_MAX, &rn) &&
        n1_read_record(fw, id, "oneli_fdt_site", f, SITE_MAX, &fn);
    if (close(fw) || !ok) return BAD_RECORD;
    return site_records(identity, s, sn, r, rn, f, fn);
}

static enum result observe_native(void){return site_observe(SELECTED);}
static enum result observe_stock(void){return site_observe(BOUNDS_INVALID);}

int main(void)
{
    (void)handset_main; (void)n1_host_slot;
    if(getpid()!=1)return 2;
    int64_t start=now_ms();
    if(start<0||start>INT64_MAX-420000)resident_hold();
    const int64_t cutoff=start+OBSERVE_MS;
    enum result identity=collect(cutoff,handset_identity);
    int64_t now=now_ms();
    if(now<start||now>=cutoff||
       (identity!=SELECTED&&identity!=BOUNDS_INVALID&&identity!=OTHER_RELEASE))
        resident_hold();
    enum result report=identity;
    if(identity!=OTHER_RELEASE){
        report=collect(cutoff,identity==SELECTED?observe_native:observe_stock);
        now=now_ms();
        if(now<start)resident_hold();
        if(now>=cutoff)report=OBS_TIMEOUT;
        if(report==SYS_UNSAFE)resident_hold();
        /* Root/result agreement was checked inside worker, before mapping.
         * Native cannot legitimately carry a positive site. */
        if(!CHOSEN_CONTROL&&identity==SELECTED&&n1_slot(report)>=1&&
           n1_slot(report)<=14)resident_hold();
    }
    if(CHOSEN_CONTROL&&report!=SELECTED)resident_hold();
    int64_t deadline=n1_deadline(start,now,report);
    if(deadline<0||!until_ms(deadline))resident_hold();
    now=now_ms();
    if(now<deadline)resident_hold();

    (void)reboot(RB_AUTOBOOT);
    int64_t retry_start=now_ms();
    if(retry_start<now||retry_start>INT64_MAX-RETRY_SECONDS*1000||
       !wait_seconds(RETRY_SECONDS))resident_hold();
    now=now_ms();
    if(now<retry_start+RETRY_SECONDS*1000)resident_hold();
    (void)reboot(RB_AUTOBOOT);
    resident_hold();
}
