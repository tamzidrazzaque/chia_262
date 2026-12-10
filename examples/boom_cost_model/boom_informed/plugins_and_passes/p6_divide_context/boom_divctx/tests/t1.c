#include <stdio.h>
#include <stdint.h>
#define N __attribute__((noinline,noclone))
N int32_t sd(int32_t a,int32_t b){return a/b;} N int32_t sm(int32_t a,int32_t b){return a%b;}
N uint32_t ud(uint32_t a,uint32_t b){return a/b;} N uint32_t um(uint32_t a,uint32_t b){return a%b;}
N int16_t hd(int16_t a,int16_t b){return a/b;} N uint8_t bm(uint8_t a,uint8_t b){return b? a%b:0;}
N int64_t ld(int64_t a,int64_t b){return a/b;}
N int kd(int b){return 1000/b;}  N unsigned kum(unsigned b){return 4000000000u%b;}
static uint64_t st=88172645463325252ULL; static uint64_t r(){st^=st<<13;st^=st>>7;st^=st<<17;return st;}
int main(){ uint64_t h=0; static const int64_t e[]={0,1,-1,2,-2,3,7,10,999,1000,1001,0x7fffffff,0x7ffffffe,-0x7fffffff,-0x7fffffffLL-1,0x40000000,0xffffffffLL,0xfffffffeLL,0x80000001LL,65536,65535,12345678};
 int ne=sizeof e/sizeof*e; 
 for(int i=0;i<3000000+ne*ne;i++){ int64_t a,b; if(i<ne*ne){a=e[i/ne];b=e[i%ne];} else {a=r()>>(r()%64); b=r()>>(r()%64); if((r()&3)==0){ /* near multiples */ int64_t q=r()>>(32+r()%32); b&=0xffff; if(!b)b=1; a=q*b+(int64_t)(r()%3)-1;}}
  int32_t sa=a,sb=b; if(sb && !(sa==INT32_MIN&&sb==-1)){h=h*31+sd(sa,sb); h=h*31+sm(sa,sb);} 
  uint32_t ua=a,ub=b; if(ub){h=h*31+ud(ua,ub);h=h*31+um(ua,ub);h=h*31+kum(ub);} if(sb)h=h*31+kd(sb);
  int16_t ha=a,hb=b; if(hb)h=h*31+hd(ha,hb); h=h*31+bm(a,b); if(b&&b!=-1)h=h*31+ld(a,b);}
 printf("%016llx\n",(unsigned long long)h);}
