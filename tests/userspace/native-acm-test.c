/* SPDX-License-Identifier: GPL-2.0-only */
/* Actual shared stream and timer code; synthetic evidence only. */
#define _GNU_SOURCE
#include <assert.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <signal.h>
#include <sys/socket.h>
#include <sys/wait.h>
#include <termios.h>
#include <time.h>
#include "../../userspace/n1-native-acm/stream.h"

static int64_t clock_ms(void)
{
    struct timespec t;assert(!clock_gettime(CLOCK_MONOTONIC,&t));
    return (int64_t)t.tv_sec*1000+t.tv_nsec/1000000;
}
static bool sleep_ms(int64_t t)
{
    struct timespec ts={.tv_sec=t/1000,.tv_nsec=t%1000*1000000};
    int rc;do{rc=clock_nanosleep(CLOCK_MONOTONIC,TIMER_ABSTIME,&ts,NULL);}while(rc==EINTR);
    return rc==0;
}
static int64_t fake_now,exit_at;
static bool fail_sleep,early_wake;
static int64_t fake_clock(void){return fake_now;}
static bool fake_sleep(int64_t next)
{
    if(fail_sleep)return false;
    fake_now=early_wake?next-1:next;return true;
}
static bool fake_exit(void){return fake_now>=exit_at;}

static void timers(void)
{
    assert(acm_native_admission(true,true,1000,1000));
    assert(acm_native_admission(true,true,1000,10999));
    assert(!acm_native_admission(true,true,1000,11000));
    assert(!acm_native_admission(false,true,1000,1000));
    assert(!acm_native_admission(true,false,1000,1000));
    assert(!acm_native_admission(true,true,1000,999));
    assert(!acm_native_admission(true,true,-1,0));
    assert(!acm_native_admission(true,true,INT64_MAX,INT64_MAX));
    assert(ACM_SETUP_MS<ACM_SESSION_MS&&ACM_SESSION_MS+15000<ACM_CLEAN_MS&&
           ACM_CLEAN_MS<ACM_RECOVERY_MS);
    fake_now=1000;exit_at=INT64_MAX;
    assert(acm_wait_recovery(1000,fake_clock,fake_sleep,fake_exit));
    assert(fake_now==181000);
    fake_now=1000;exit_at=1100;
    assert(acm_wait_recovery(1000,fake_clock,fake_sleep,fake_exit));
    assert(fake_now==27000); /* wait for indicator cleanup */
    fake_now=1000;exit_at=55300;
    assert(acm_wait_recovery(1000,fake_clock,fake_sleep,fake_exit));
    assert(fake_now==55300);
    fake_now=999;assert(!acm_wait_recovery(1000,fake_clock,fake_sleep,fake_exit));
    fake_now=1000;fail_sleep=true;assert(!acm_wait_recovery(1000,fake_clock,fake_sleep,fake_exit));
    fail_sleep=false;early_wake=true;assert(!acm_wait_recovery(1000,fake_clock,fake_sleep,fake_exit));
    early_wake=false;
    puts("PASS native-only admission and independent deadline/early clean exit/clock failure");
}
static void parser(void)
{
    struct acm_line l={0};
    const char *words[]={"help","ping","uname","identity","udc","dmesg","exit"};
    for(unsigned i=0;i<7;i++){
        for(const char *p=words[i];*p;p++)assert(acm_feed(&l,(unsigned char)*p)==ACM_NONE);
        assert(acm_feed(&l,'\r')==(enum acm_command)(ACM_HELP+i));
        assert(acm_feed(&l,'\n')==ACM_NONE);
    }
    const char *bad[]={"ping;exit","exit ","/bin/sh","dmesg -c","cat /dev/block","PING","exit\033"};
    for(unsigned i=0;i<sizeof(bad)/sizeof(*bad);i++){
        for(const char *p=bad[i];*p;p++)assert(acm_feed(&l,(unsigned char)*p)==ACM_NONE);
        assert(acm_feed(&l,'\n')==ACM_INVALID);
    }
    for(unsigned i=0;i<200;i++)assert(acm_feed(&l,'a')==ACM_NONE);
    assert(acm_feed(&l,'\n')==ACM_INVALID);
    assert(acm_feed(&l,0)==ACM_NONE&&acm_feed(&l,'\n')==ACM_INVALID);
    assert(acm_feed(&l,'\n')==ACM_NONE);
    unsigned maj,min,v;
    assert(acm_dev((unsigned char*)"253:0\n",6,&maj,&min)&&maj==253&&min==0);
    assert(acm_dev((unsigned char*)"4095:1048575\n",13,&maj,&min)&&maj==4095&&min==1048575);
    const char *bdev[]={"0:0\n","253:-1\n","253:00\n","253:0","4096:0\n","253:1048576\n",
                         "253:0:1\n","0253:0\n","253:\n","253:999999999999999999999\n"};
    for(unsigned i=0;i<sizeof(bdev)/sizeof(*bdev);i++)
        assert(!acm_dev((const unsigned char*)bdev[i],strlen(bdev[i]),&maj,&min));
    assert(acm_uint((unsigned char*)"7",1,7,&v)&&v==7);
    assert(!acm_uint((unsigned char*)"8",1,7,&v));
    char ctrl[]={'A','\033','\0','\n','\t',(char)255};
    acm_sanitize(ctrl,sizeof(ctrl));assert(!memcmp(ctrl,"A??\n\t?",6));
    puts("PASS exact commands, CRLF, invalid/oversized input, device numbers and log sanitization");
}
static bool reply(void *unused,int fd,enum acm_command cmd,int64_t end)
{
    (void)unused;
    static const char *const answers[]={"","","HELP\n","PONG\n","RELEASE\n","IDENTITY\n","UDC\n","LOG\n","EXIT\n"};
    const char *s=cmd==ACM_INVALID?"ERR\n":answers[cmd];
    return acm_stream_write(fd,s,strlen(s),end,clock_ms);
}
static void send_all(int fd,const char *s)
{
    size_t n=strlen(s);
    while(n){ssize_t z=write(fd,s,n);assert(z>0);s+=z;n-=(size_t)z;}
}
static void expect(int fd,const char *s)
{
    for(size_t i=0;s[i];i++){
        struct pollfd f={.fd=fd,.events=POLLIN};
        assert(poll(&f,1,3000)==1&&(f.revents&POLLIN));
        char c;assert(read(fd,&c,1)==1&&c==s[i]);
    }
}
static void pty_roundtrip(void)
{
    int m=posix_openpt(O_RDWR|O_NOCTTY|O_CLOEXEC);assert(m>=0&&!grantpt(m)&&!unlockpt(m));
    char *name=ptsname(m);assert(name);
    int s=open(name,O_RDWR|O_NOCTTY|O_NONBLOCK|O_CLOEXEC);assert(s>=0);
    struct termios t;assert(!tcgetattr(s,&t));cfmakeraw(&t);assert(!tcsetattr(s,TCSANOW,&t));
    pid_t p=fork();assert(p>=0);
    if(!p){
        close(m);
        bool exited=acm_stream_serve(s,clock_ms()+5000,clock_ms,sleep_ms,reply,NULL);
        close(s);_exit(exited?0:1);
    }
    close(s);
    send_all(m,"pi");send_all(m,"ng\r\n");expect(m,"PONG\n");
    send_all(m,"uname\nidentity\nudc\ndmesg\n");expect(m,"RELEASE\nIDENTITY\nUDC\nLOG\n");
    send_all(m,"exit;reboot\n");expect(m,"ERR\n");
    send_all(m,"exit\r\n");expect(m,"EXIT\n");
    int st;assert(waitpid(p,&st,0)==p&&WIFEXITED(st)&&WEXITSTATUS(st)==0);close(m);
    puts("PASS bidirectional actual PTY stream with fragmented input, evidence replies and exit");
}
static void timeout_io(void)
{
    int s[2];assert(!socketpair(AF_UNIX,SOCK_STREAM|SOCK_NONBLOCK,0,s));
    int64_t start=clock_ms();
    assert(!acm_stream_serve(s[0],start+250,clock_ms,sleep_ms,reply,NULL));
    assert(clock_ms()>=start+250&&clock_ms()<start+2000);
    close(s[1]);start=clock_ms();
    assert(!acm_stream_serve(s[0],start+250,clock_ms,sleep_ms,reply,NULL));
    assert(clock_ms()>=start+250&&clock_ms()<start+2000);close(s[0]);
    assert(!socketpair(AF_UNIX,SOCK_STREAM|SOCK_NONBLOCK,0,s));
    char buf[4096]={0};
    while(write(s[0],buf,sizeof(buf))>0){}
    assert(errno==EAGAIN||errno==EWOULDBLOCK);
    start=clock_ms();
    assert(!acm_stream_write(s[0],"blocked",7,start+250,clock_ms));
    assert(clock_ms()>=start+250&&clock_ms()<start+2000);
    close(s[0]);close(s[1]);
    puts("PASS silence, pre-open disconnect and backpressure bounded by monotonic deadline");
}
int main(void)
{
    alarm(20);signal(SIGPIPE,SIG_IGN);
    timers();parser();pty_roundtrip();timeout_io();
    puts("NATIVE_ACM_FIXTURE_PASS");
    return 0;
}
