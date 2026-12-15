/* SPDX-License-Identifier: GPL-2.0-only */
/* Small SHA-256 over bounded immutable module bytes, no crypto device,
 * external executable or dynamic dependency. Standard FIPS 180-4 rounds. */
static uint32_t shrrot(uint32_t x,unsigned n){return (x>>n)|(x<<(32-n));}
static void desc_sha_block(uint32_t s[8],const unsigned char b[64])
{
    static const uint32_t k[64]={
        0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,
        0xd807aa98,0x12835b01,0x243185be,0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174,
        0xe49b69c1,0xefbe4786,0x0fc19dc6,0x240ca1cc,0x2de92c6f,0x4a7484aa,0x5cb0a9dc,0x76f988da,
        0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7,0xc6e00bf3,0xd5a79147,0x06ca6351,0x14292967,
        0x27b70a85,0x2e1b2138,0x4d2c6dfc,0x53380d13,0x650a7354,0x766a0abb,0x81c2c92e,0x92722c85,
        0xa2bfe8a1,0xa81a664b,0xc24b8b70,0xc76c51a3,0xd192e819,0xd6990624,0xf40e3585,0x106aa070,
        0x19a4c116,0x1e376c08,0x2748774c,0x34b0bcb5,0x391c0cb3,0x4ed8aa4a,0x5b9cca4f,0x682e6ff3,
        0x748f82ee,0x78a5636f,0x84c87814,0x8cc70208,0x90befffa,0xa4506ceb,0xbef9a3f7,0xc67178f2};
    uint32_t w[64];
    for(unsigned i=0;i<16;i++)w[i]=(uint32_t)b[4*i]<<24|(uint32_t)b[4*i+1]<<16|
        (uint32_t)b[4*i+2]<<8|b[4*i+3];
    for(unsigned i=16;i<64;i++){
        uint32_t a=w[i-15],z=w[i-2];
        w[i]=w[i-16]+(shrrot(a,7)^shrrot(a,18)^(a>>3))+w[i-7]+
            (shrrot(z,17)^shrrot(z,19)^(z>>10));
    }
    uint32_t a=s[0],c=s[1],d=s[2],e=s[3],f=s[4],g=s[5],h=s[6],j=s[7];
    for(unsigned i=0;i<64;i++){
        uint32_t t=j+(shrrot(f,6)^shrrot(f,11)^shrrot(f,25))+((f&g)^(~f&h))+k[i]+w[i];
        uint32_t u=(shrrot(a,2)^shrrot(a,13)^shrrot(a,22))+((a&c)^(a&d)^(c&d));
        j=h;h=g;g=f;f=e+t;e=d;d=c;c=a;a=t+u;
    }
    s[0]+=a;s[1]+=c;s[2]+=d;s[3]+=e;s[4]+=f;s[5]+=g;s[6]+=h;s[7]+=j;
}
static void desc_sha256(const unsigned char *p,size_t n,char out[65])
{
    uint32_t s[8]={0x6a09e667,0xbb67ae85,0x3c6ef372,0xa54ff53a,
        0x510e527f,0x9b05688c,0x1f83d9ab,0x5be0cd19};
    uint64_t bits=(uint64_t)n*8;
    while(n>=64){desc_sha_block(s,p);p+=64;n-=64;}
    unsigned char tail[128]={0};memcpy(tail,p,n);tail[n]=0x80;
    size_t len=n<56?64:128;
    for(unsigned i=0;i<8;i++)tail[len-1-i]=(unsigned char)(bits>>(8*i));
    desc_sha_block(s,tail);if(len==128)desc_sha_block(s,tail+64);
    static const char digits[]="0123456789abcdef";
    for(unsigned i=0;i<8;i++)for(unsigned j=0;j<8;j++)
        out[8*i+j]=digits[(s[i]>>(28-4*j))&15];
    out[64]=0;
}
static bool desc_digest(const unsigned char *p,size_t n,const struct module_pin *pin)
{
    char hex[65];if(n!=pin->bytes)return false;
    desc_sha256(p,n,hex);return !strcmp(hex,pin->sha);
}
