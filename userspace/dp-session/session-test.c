/* SPDX-License-Identifier: GPL-2.0-only */
#include <assert.h>
#include <stdio.h>
#include "../dp-toolkit/session-policy.h"
int main(void)
{
    const int64_t end=570000;
    assert(dp_session_action(100,end,false,false,false)==DP_WAIT);
    assert(dp_session_action(200,end,true,false,false)==DP_START);
    assert(dp_session_action(300,end,true,true,false)==DP_WAIT);
    assert(dp_session_action(400,end,false,true,false)==DP_STOP_SHELL);
    assert(dp_session_action(500,end,false,false,false)==DP_WAIT);
    assert(dp_session_action(600,end,true,false,false)==DP_START);
    assert(dp_session_action(700,end,true,true,true)==DP_FINISH_EXIT);
    assert(dp_session_action(800,end,false,false,true)==DP_FINISH_EXIT);
    assert(dp_session_action(end,end,true,true,true)==DP_FINISH_TIMEOUT);
    assert(dp_session_action(-1,end,true,false,false)==DP_FINISH_TIMEOUT);
    puts("SESSION_POLICY_PASS");
    return 0;
}
