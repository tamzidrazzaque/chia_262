#include <stdio.h>
#include <stdint.h>
#include <limits.h>
#define NI __attribute__((noinline))
NI unsigned u32r(unsigned a, unsigned d){ return a % d; }
NI unsigned u32q(unsigned a, unsigned d){ return a / d; }
NI int s32r(int a, int d){ return a % d; }
NI int s32q(int a, int d){ return a / d; }
NI unsigned long u64r(unsigned long a, unsigned long d){ return a % d; }
NI long s64q(long a, long d){ return a / d; }
NI long s64r(long a, long d){ return a % d; }
NI int loopy(int *p, int n, int m){ int s=0; for(int i=0;i<n;i++) s += p[i] % m; return s; }
int main(void){
  uint64_t x=88172645463325252ull, s=0; static int arr[256];
  long edge[] = {0,1,-1,2,-2,3,7,-7,INT_MAX,INT_MIN,INT_MAX-1,INT_MIN+1,LONG_MAX,LONG_MIN,100,-100};
  for (int i=0;i<16;i++) for (int j=0;j<16;j++){ long a=edge[i], d=edge[j]; if(!d) continue;
    if (!(a==LONG_MIN && d==-1)) s = s*7 + s64q(a,d) + s64r(a,d);
    if (!((int)a==INT_MIN && (int)d==-1)) s = s*7 + s32q((int)a,(int)d) + s32r((int)a,(int)d);
    s = s*7 + u32r(a,d) + u32q(a,d) + u64r(a,d); }
  for (int it=0; it<300000; it++){
    x^=x<<13;x^=x>>7;x^=x<<17; uint64_t a=x>>(x%64); x^=x<<13;x^=x>>7;x^=x<<17; uint64_t d=(x>>(x%64))|1;
    if ((unsigned)d==0) d|=2;
    s = s*31 + u32r(a,d) + u32q(a,d) + u64r(a,d);
    if (!((int)a==INT_MIN && (int)d==-1)) s += s32r(a,d) + s32q(a,d);
    if (!((long)a==LONG_MIN && (long)d==-1)) s += s64q(a,d) + s64r(a,d);
    arr[it&255] = (int)a; if ((it&255)==255) s += loopy(arr, 256, (int)d | 1);
  }
  printf("%llu\n",(unsigned long long)s); return 0; }
