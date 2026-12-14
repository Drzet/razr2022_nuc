/* SPDX-License-Identifier: GPL-2.0-only */
/* N1 handset consumer. Included after the accepted R42/N1 helpers. */
enum handset_tree { TREE_UNKNOWN, TREE_NATIVE, TREE_STOCK };
enum { COMPAT_LIMIT = 256, MSM_LIMIT = 128 };

/* Match complete NUL-terminated strings, never a substring. Stock accepts
 * the same board/MSM identity predicate as N1, plus a conservative guard
 * against mixed native or emulator identities. Unknown tokens are not proof
 * of another board; only the exact oneli token and IDs qualify. */
static enum handset_tree tree_kind(const unsigned char *b, size_t n)
{
    static const char native[] = "motorola,oneli\0qcom,sm8475";
    if (n == sizeof(native) && !memcmp(b, native, n)) return TREE_NATIVE;
    bool stock=false;
    if (!n || n > COMPAT_LIMIT || b[n-1]) return TREE_UNKNOWN;
    for (size_t i=0; i<n;) {
        const unsigned char *end=memchr(b+i,0,n-i);
        if (!end || end==b+i) return TREE_UNKNOWN;
        size_t len=(size_t)(end-(b+i));
        for (size_t j=0;j<len;++j)
            if (b[i+j]<0x21 || b[i+j]>0x7e) return TREE_UNKNOWN;
        /* Reject duplicate tokens, including duplicate board identity. */
        for (size_t j=0;j<i;) {
            size_t old=strlen((const char *)b+j);
            if (old==len && !memcmp(b+j,b+i,len)) return TREE_UNKNOWN;
            j+=old+1;
        }
        if (!strcmp((const char *)b+i,"motorola,oneli") ||
            !strcmp((const char *)b+i,"linux,dummy-virt"))
            return TREE_UNKNOWN;
        if (!strcmp((const char *)b+i,"moto,oneli")) stock=true;
        i+=len+1;
    }
    return stock?TREE_STOCK:TREE_UNKNOWN;
}

static uint32_t handset_be32(const unsigned char *p)
{
    return ((uint32_t)p[0]<<24)|((uint32_t)p[1]<<16)|
           ((uint32_t)p[2]<<8)|p[3];
}

static bool stock_ids(int fd,uint64_t id)
{
    unsigned char board[9],msm[MSM_LIMIT+1],cells[5];
    size_t n=0;
    if (!n1_read_record(fd,id,"#address-cells",cells,4,&n) ||
        n!=4 || handset_be32(cells)!=2 ||
        !n1_read_record(fd,id,"#size-cells",cells,4,&n) ||
        n!=4 || handset_be32(cells)!=2 ||
        !n1_read_record(fd,id,"qcom,board-id",board,8,&n) ||
        n!=8 || handset_be32(board)!=0x45 || handset_be32(board+4)!=0xc000 ||
        !n1_read_record(fd,id,"qcom,msm-id",msm,MSM_LIMIT,&n) ||
        !n || n%8) return false;
    for (size_t i=0;i<n;i+=8)
        if (handset_be32(msm+i)==530 && handset_be32(msm+i+4)==0x10000)
            return true;
    return false;
}

/* Caller is the bounded worker. Require a RAM root even when an existing
 * read-only sysfs is supplied. No follow at every path component and same
 * verified sysfs mount for the live OF root and all property reads. */
static enum handset_tree observe_tree(void)
{
    int root=open("/",DIR_FLAGS|O_NOFOLLOW),sys=-1;
    uint64_t id;
    struct statfs fs;
    if(root<0)return TREE_UNKNOWN;
    if(fstatfs(root,&fs) || (fs.f_type!=RAMFS_MAGIC && fs.f_type!=TMPFS_MAGIC)){
        close(root);return TREE_UNKNOWN;
    }
    enum result prep=prepare_sys(root,&sys,&id);
    if(close(root)||prep!=SELECTED){
        if(sys>=0)close(sys);
        return TREE_UNKNOWN;
    }
    const char *names[]={"firmware","devicetree","base"};
    int fd=sys;
    for(size_t i=0;i<sizeof(names)/sizeof(names[0]);++i){
        int next=openat(fd,names[i],DIR_FLAGS|O_NOFOLLOW);
        if(close(fd)||next<0){if(next>=0)close(next);return TREE_UNKNOWN;}
        fd=next;
        if(!verified_sysfs(fd,id)){close(fd);return TREE_UNKNOWN;}
    }
    unsigned char b[COMPAT_LIMIT+1];size_t n=0;
    enum handset_tree kind=TREE_UNKNOWN;
    if(n1_read_record(fd,id,"compatible",b,COMPAT_LIMIT,&n))
        kind=tree_kind(b,n);
    if(kind==TREE_STOCK && !stock_ids(fd,id))kind=TREE_UNKNOWN;
    if(close(fd))kind=TREE_UNKNOWN;
    return kind;
}

/* Worker one returns identity before the observation worker may read either
 * status file. Use R42's one-byte result transport without changing its ABI.
 * Unknown identity/worker timeout is NOT the slot-zero observation case:
 * it cannot authorize a reset. Release error is slot15 only on known root. */
static enum result handset_identity(void)
{
    struct utsname u;
    bool release_ok=!uname(&u)&&memchr(u.release,0,sizeof(u.release))&&
                    !strcmp(u.release,EXPECTED_RELEASE);
    enum handset_tree kind=observe_tree();
    if(kind==TREE_UNKNOWN)return SYS_UNSAFE;
    if(!release_ok)return OTHER_RELEASE;
    return kind==TREE_NATIVE?SELECTED:BOUNDS_INVALID;
}

/* Status/reason logic remains byte-for-byte accepted. A positive selected
 * result must agree with selected root; a recognized rejection must agree
 * with fallback root. Bad/absent data on a recognized root is slot0. */
static bool coherent(enum result identity,enum result report)
{
    unsigned slot=n1_slot(report);
    if(slot==0||slot==15)return true;
    return (identity==SELECTED && slot==1) ||
           (identity==BOUNDS_INVALID && slot>=2 && slot<=14);
}

static int handset_main(void)
{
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
        report=collect(cutoff,n1_observe);
        now=now_ms();
        if(now<start)resident_hold();
        if(now>=cutoff)report=OBS_TIMEOUT;
        if(!coherent(identity,report))resident_hold();
    }
    int64_t deadline=n1_deadline(start,now,report);
    if(deadline<0||!until_ms(deadline))resident_hold();
    now=now_ms();
    if(now<deadline)resident_hold();

    /* Ordinary reset only. No sync, RESTART2, poweroff, sysrq, module or
     * firmware actions. A nonreturning kernel restart is outside PID1's
     * control. If returned, allow exactly one delayed ordinary retry. */
    (void)reboot(RB_AUTOBOOT);
    int64_t retry_start=now_ms();
    if(retry_start<now||retry_start>INT64_MAX-RETRY_SECONDS*1000||
       !wait_seconds(RETRY_SECONDS))resident_hold();
    now=now_ms();
    if(now<retry_start+RETRY_SECONDS*1000)resident_hold();
    (void)reboot(RB_AUTOBOOT);
    resident_hold();
}
