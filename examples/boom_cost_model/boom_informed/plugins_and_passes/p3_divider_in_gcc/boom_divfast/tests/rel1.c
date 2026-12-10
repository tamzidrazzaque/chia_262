/* relation idioms; each function's result is checked against a -O0 reference build */
#include <stdio.h>
#include <stdint.h>
#define NI __attribute__((noinline))
NI unsigned f1(unsigned i, unsigned n){ if (i < n) return i % n; return 0; }
NI unsigned f2(unsigned i, unsigned n){ if (i < n) return i / n; return 7; }
NI int f3(int i, int n){ if (i >= 0 && i < n) return i % n; return 0; }
NI unsigned f4(unsigned *b, unsigned n, unsigned k){ unsigned h=0; for (unsigned j=0;j<k;j++){ h = (h+1) % n; b[h]++; } return h; }
NI unsigned f5(unsigned x, unsigned n){ unsigned h = x % n; return (h + 1) % n; }
NI unsigned long f6(unsigned long x, unsigned long n){ unsigned long h = x % n; return (h + 1) / n; }
NI int f7(int x, int n){ if (n <= 0 || x < 0) return -1; int h = x % n; return (h + 1) % n; }
NI unsigned f8(unsigned x, unsigned n, unsigned y){ unsigned h = x % n; return (h + y) % n; } /* not provable */
NI int f9(int x, int n){ int h = x % n; return (h + 1) % n; } /* signed, not provable */
NI unsigned f10(unsigned *b, unsigned n, unsigned k){ unsigned h=k % n; for (unsigned j=0;j<k;j++){ h = (h+3) % n; h = h % n; b[h]++; } return h; }
int main(void){
  static unsigned buf[1<<16]; uint64_t x=88172645463325252ull, s=0;
  for (int it=0; it<200000; it++){
    x^=x<<13;x^=x>>7;x^=x<<17; unsigned a=x>>(x%40); x^=x<<13;x^=x>>7;x^=x<<17; unsigned n=(x>>(x%48))|1;
    unsigned nn = (n & 0xffff) | 1;
    s = s*31 + f1(a,n) + f2(a,n)*3 + f3((int)a,(int)n) + f5(a,n) + f6(a,n) + f7((int)a,(int)n) + f8(a,n,x) + f9((int)a,(int)n|1);
    if (it % 1000 == 0) s += f4(buf, nn, 3000) + f10(buf, nn, 2000);
  }
  printf("%llu\n",(unsigned long long)s); return 0; }
