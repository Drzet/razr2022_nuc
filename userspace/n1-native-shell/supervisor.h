/* SPDX-License-Identifier: GPL-2.0-only */
/* Common terminal setup and finite child supervisor. No device-specific I/O. */
#ifndef ONELI_SHELL_SUPERVISOR
#define ONELI_SHELL_SUPERVISOR
#include <sys/ioctl.h>
#include <sys/resource.h>
#include <sys/prctl.h>
#include <sys/wait.h>
#include <sys/types.h>
#include <signal.h>
#include <termios.h>
#include <unistd.h>
#include <fcntl.h>
#include <errno.h>
#include <stdint.h>
#include <stdbool.h>

typedef int64_t (*shell_clock)(void);
typedef bool (*shell_sleep)(int64_t);
static bool shell_terminal(int fd)
{
    if(setsid()<0||ioctl(fd,TIOCSCTTY,0)<0)return false;
    struct termios t;
    if(tcgetattr(fd,&t))return false;
    t.c_iflag=ICRNL|BRKINT;
    t.c_oflag=OPOST|ONLCR;
    t.c_lflag=ISIG|ICANON|ECHO|ECHOE|ECHOK;
    t.c_cflag=(t.c_cflag&~(CSIZE|PARENB|CSTOPB))|CS8|CREAD|CLOCAL;
    t.c_cc[VINTR]=3;t.c_cc[VQUIT]=28;t.c_cc[VERASE]=127;
    t.c_cc[VKILL]=21;t.c_cc[VEOF]=4;t.c_cc[VSUSP]=26;
    t.c_cc[VMIN]=1;t.c_cc[VTIME]=0;
    int flags=fcntl(fd,F_GETFL);
    struct winsize ws={.ws_row=24,.ws_col=80};
    if(flags<0||fcntl(fd,F_SETFL,flags&~O_NONBLOCK)||
       tcsetattr(fd,TCSANOW,&t)||ioctl(fd,TIOCSWINSZ,&ws)||
       tcsetpgrp(fd,getpgrp()))return false;
    for(int i=0;i<3;i++)if(dup2(fd,i)!=i)return false;
    return true;
}
static bool shell_limit(int resource,rlim_t value)
{
    struct rlimit l={value,value};
    return !setrlimit(resource,&l);
}
/* A namespace-init child exiting destroys its remaining PID namespace
 * processes. On timeout kill that child, never the gadget worker or PID1.
 * Bound reaping separately; the outer PID1 deadline is independent. */
static bool shell_supervise(pid_t child,int64_t end,shell_clock clock,shell_sleep sleep)
{
    if(child<=0)return false;
    int status;
    for(;;){
        pid_t p=waitpid(child,&status,WNOHANG);
        if(p==child)return WIFEXITED(status)&&WEXITSTATUS(status)==0;
        if(p<0&&errno!=EINTR)return false;
        int64_t now=clock();
        if(now<0||now>=end||!sleep(end-now>100?now+100:end))break;
    }
    (void)kill(child,SIGKILL);
    int64_t now=clock();
    if(now<0||now>INT64_MAX-1000)return false;
    int64_t reap=now+1000;
    while((now=clock())>=0&&now<reap){
        pid_t p=waitpid(child,&status,WNOHANG);
        if(p==child||(p<0&&errno!=EINTR))break;
        if(!sleep(reap-now>50?now+50:reap))break;
    }
    return false;
}
#endif
