/* SPDX-License-Identifier: GPL-2.0-only */
#include <stdio.h>
#include <stdint.h>
#include <string.h>
#include <stdlib.h>

static int decode(const unsigned char *b, size_t n)
{
    static const unsigned char magic[8]={0,255,255,255,255,255,255,0};
    if(!n){puts("EDID absent");return 2;}
    if(n<128 || n%128 || memcmp(b,magic,8) || n!=128u*(1u+b[126])){
        puts("EDID invalid: header or length");return 3;
    }
    for(size_t i=0;i<n;i+=128){
        unsigned sum=0;
        for(size_t j=0;j<128;j++)sum+=b[i+j];
        if(sum&255){printf("EDID invalid: checksum block %zu\n",i/128);return 3;}
    }
    unsigned vendor=(b[8]<<8)|b[9];
    printf("EDID valid blocks=%zu version=%u.%u manufacturer=%c%c%c product=%04x\n",
        n/128,b[18],b[19],'@'+((vendor>>10)&31),'@'+((vendor>>5)&31),'@'+(vendor&31),
        b[10]|(b[11]<<8));
    for(unsigned off=54;off<=108;off+=18){
        const unsigned char *d=b+off;
        unsigned clk=(d[0]|(d[1]<<8))*10000u;
        if(!clk)continue;
        unsigned x=d[2]|((d[4]&240)<<4), xb=d[3]|((d[4]&15)<<8);
        unsigned y=d[5]|((d[7]&240)<<4), yb=d[6]|((d[7]&15)<<8);
        if(!x||!y||!xb||!yb){puts("EDID invalid: detailed timing");return 3;}
        unsigned long long hz1000=1000ull*clk/((x+xb)*(y+yb));
        printf("base DTD %ux%u %llu.%03llu Hz%s\n",x,y,hz1000/1000,hz1000%1000,
            (d[17]&128)?" interlaced":"");
    }
    puts("Extension checksums verified; extension timings not decoded. Use DRM advertised modes for selection.");
    return 0;
}

int main(int argc,char **argv)
{
    if(argc!=2){fprintf(stderr,"usage: dp-edid EDID_FILE\n");return 1;}
    FILE *f=fopen(argv[1],"rb");
    if(!f){perror(argv[1]);return 1;}
    unsigned char b[32769];
    size_t n=fread(b,1,sizeof b,f);
    int failed=ferror(f);
    fclose(f);
    if(failed){puts("EDID read failed");return 1;}
    return decode(b,n);
}
