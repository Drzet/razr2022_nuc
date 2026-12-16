/* SPDX-License-Identifier: GPL-2.0-only */
/* Bounded local diagnostic vocabulary. No shell expansion or arbitrary I/O. */
#ifndef ONELI_ACM_SESSION_H
#define ONELI_ACM_SESSION_H
#include <stdbool.h>
#include <stdint.h>
#include <stddef.h>
#include <string.h>
#include <stdatomic.h>
enum { ACM_SETUP_MS=20000, ACM_SESSION_MS=165000, ACM_CLEAN_MS=177000,
       ACM_RECOVERY_MS=180000, ACM_EARLY_EXIT_MS=26000,
       ACM_LINE_MAX=64, ACM_LOG_MAX=32768, ACM_WRITE_MS=5000 };
enum acm_command { ACM_NONE, ACM_INVALID, ACM_HELP, ACM_PING, ACM_UNAME,
    ACM_IDENTITY, ACM_UDC, ACM_DMESG, ACM_EXIT };
struct acm_line { char buf[ACM_LINE_MAX+1]; size_t len; bool bad; };
static enum acm_command acm_feed(struct acm_line *line,unsigned char c)
{
    if(c!='\r'&&c!='\n'){
        if(c<32||c>126||line->len==ACM_LINE_MAX)line->bad=true;
        else if(!line->bad)line->buf[line->len++]=(char)c;
        return ACM_NONE;
    }
    enum acm_command result=ACM_INVALID;
    if(!line->bad){
        line->buf[line->len]=0;
        if(!line->len)result=ACM_NONE;
        else if(!strcmp(line->buf,"help"))result=ACM_HELP;
        else if(!strcmp(line->buf,"ping"))result=ACM_PING;
        else if(!strcmp(line->buf,"uname"))result=ACM_UNAME;
        else if(!strcmp(line->buf,"identity"))result=ACM_IDENTITY;
        else if(!strcmp(line->buf,"udc"))result=ACM_UDC;
        else if(!strcmp(line->buf,"dmesg"))result=ACM_DMESG;
        else if(!strcmp(line->buf,"exit"))result=ACM_EXIT;
    }
    line->len=0;line->bad=false;return result;
}
/* Do not pass terminal control bytes from kernel messages to the host. */
static void acm_sanitize(char *p,size_t n)
{
    for(size_t i=0;i<n;i++){
        unsigned char c=(unsigned char)p[i];
        if((c<32&&c!='\n'&&c!='\t')||c>126)p[i]='?';
    }
}
/* Exact decimal, newline terminated; no signs, spaces, leading zeroes or overflow. */
static bool acm_uint(const unsigned char *p,size_t n,unsigned max,unsigned *out)
{
    if(!n||(n>1&&p[0]=='0'))return false;
    unsigned v=0;
    for(size_t i=0;i<n;i++){
        if(p[i]<'0'||p[i]>'9')return false;
        unsigned digit=p[i]-'0';
        if(digit>max||v>(max-digit)/10)return false;
        v=v*10+digit;
    }
    *out=v;return true;
}
static bool acm_dev(const unsigned char *p,size_t n,unsigned *maj,unsigned *min)
{
    if(n<4||p[n-1]!='\n')return false;
    const unsigned char *sep=memchr(p,':',n-1);
    if(!sep)return false;
    size_t a=(size_t)(sep-p);
    return acm_uint(p,a,4095,maj)&&*maj!=0&&
           acm_uint(sep+1,n-a-2,1048575,min);
}
static bool acm_native_admission(bool native,bool selected,int64_t start,int64_t now)
{
    return native&&selected&&start>=0&&start<=INT64_MAX-ACM_RECOVERY_MS&&
           now>=start&&now<start+10000;
}
static bool acm_recovery_due(int64_t start,int64_t now,bool exited)
{
    return start>=0&&start<=INT64_MAX-ACM_RECOVERY_MS&&now>=start&&
        (now>=start+ACM_RECOVERY_MS||(exited&&now>=start+ACM_EARLY_EXIT_MS));
}
#endif
