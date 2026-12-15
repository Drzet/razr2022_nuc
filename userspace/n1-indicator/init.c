/* SPDX-License-Identifier: GPL-2.0-only */
#include "../n1-calibration/core.h"
#define CHOSEN_CONTROL 1
#define main unused_discard_main
#include "../n1-chosen-discard/profile.h"
#undef main
#include "contract.h"
#include "milestone.h"
static void indicator_bound(void);
#include "transport.h"
#include "linux.h"
static const char indicator_marker[] __attribute__((used,retain))=INDICATOR_MARKER;
static const char descriptor_marker[] __attribute__((used,retain))=DESC_MARKER;
int main(void)
{
    (void)handset_main; (void)n1_host_slot;
    if(getpid()!=1)return 2;
    if(strcmp(EXPECTED_RELEASE,DESCRIPTOR_RELEASE))resident_hold();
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
        /* Root/result agreement checked before mapping. The new grid
         * reserves slot1 exclusively for SELECTED; all others reject. */
        if(!CHOSEN_CONTROL&&!coherent(identity,report))resident_hold();
    }
    if(CHOSEN_CONTROL&&report!=SELECTED)resident_hold();
    int64_t deadline=n1_deadline(start,now,report);
    indicator_prepare(identity,report,start,deadline);
    descriptor_launch(identity,report,start,deadline);
    indicator_start(start);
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
