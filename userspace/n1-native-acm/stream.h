/* SPDX-License-Identifier: GPL-2.0-only */
/* Shared production nonblocking stream loop; independently exercised on PTYs.
 * All hardware evidence retrieval is supplied by a narrow command callback. */
#ifndef ONELI_ACM_STREAM_H
#define ONELI_ACM_STREAM_H
#include "session.h"
#include <errno.h>
#include <poll.h>
#include <unistd.h>
typedef int64_t (*acm_clock)(void);
typedef bool (*acm_sleeper)(int64_t);
typedef bool (*acm_reply)(void *,int,enum acm_command,int64_t);
typedef bool (*acm_exit_check)(void);
static bool acm_wait_recovery(int64_t start,acm_clock clock,acm_sleeper sleep,acm_exit_check exited)
{
    if(start<0||start>INT64_MAX-ACM_RECOVERY_MS)return false;
    int64_t last=start,limit=start+ACM_RECOVERY_MS;
    for(;;){
        int64_t now=clock();
        if(now<last)return false;
        if(acm_recovery_due(start,now,exited()))return true;
        int64_t next=limit-now>100?now+100:limit;
        if(!sleep(next))return false;
        last=next;
    }
}
static bool acm_before_end(acm_clock clock,int64_t end)
{
    int64_t now=clock();return now>=0&&now<end;
}
static bool acm_stream_write(int fd,const char *p,size_t n,int64_t end,acm_clock clock)
{
    int64_t now=clock();
    if(now<0||now>=end)return false;
    if(end-now>ACM_WRITE_MS)end=now+ACM_WRITE_MS;
    while(n&&acm_before_end(clock,end)){
        struct pollfd f={.fd=fd,.events=POLLOUT};
        int rc=poll(&f,1,100);
        if(rc<0){if(errno==EINTR)continue;return false;}
        if(!rc)continue;
        if(f.revents&(POLLERR|POLLHUP|POLLNVAL))return false;
        if(!(f.revents&POLLOUT))continue;
        if(!acm_before_end(clock,end))return false;
        ssize_t z=write(fd,p,n);
        if(z<0&&(errno==EAGAIN||errno==EINTR))continue;
        if(z<=0||(size_t)z>n)return false;
        p+=z;n-=(size_t)z;
    }
    return n==0;
}
static bool acm_stream_serve(int fd,int64_t end,acm_clock clock,acm_sleeper sleep,
                             acm_reply reply,void *ctx)
{
    struct acm_line line={0};
    bool seen=false;
    while(acm_before_end(clock,end)){
        struct pollfd f={.fd=fd,.events=POLLIN};
        int rc=poll(&f,1,100);
        if(rc<0){if(errno==EINTR)continue;break;}
        if(!rc)continue;
        if(f.revents&(POLLERR|POLLHUP|POLLNVAL)){
            if(seen)break;
            int64_t now=clock();
            if(now<0||now>=end||!sleep(end-now>100?now+100:end))break;
            continue;
        }
        if(!(f.revents&POLLIN))continue;
        if(!acm_before_end(clock,end))break;
        unsigned char buf[128];
        ssize_t n=read(fd,buf,sizeof(buf));
        if(n<0&&(errno==EAGAIN||errno==EINTR))continue;
        if(n<=0)break;
        for(ssize_t i=0;i<n&&acm_before_end(clock,end);i++){
            enum acm_command cmd=acm_feed(&line,buf[i]);
            if(cmd==ACM_NONE)continue;
            seen=true;
            if(!reply(ctx,fd,cmd,end))return false;
            if(cmd==ACM_EXIT)return true;
        }
    }
    return false;
}
#endif
