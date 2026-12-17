/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef ONELI_DP_SESSION_POLICY
#define ONELI_DP_SESSION_POLICY
#include <stdbool.h>
#include <stdint.h>
enum dp_action { DP_WAIT, DP_START, DP_STOP_SHELL, DP_FINISH_EXIT, DP_FINISH_TIMEOUT };
/* Only an explicit local recovery marker is an operator exit. Loss of USB
 * configuration or exit of ash is not sufficient evidence. Never extend end. */
static inline enum dp_action dp_session_action(int64_t now,int64_t end,
    bool configured,bool child_live,bool exit_requested)
{
    if(now<0||now>=end)return DP_FINISH_TIMEOUT;
    if(exit_requested)return DP_FINISH_EXIT;
    if(child_live&&!configured)return DP_STOP_SHELL;
    if(!child_live&&configured)return DP_START;
    return DP_WAIT;
}
#endif
