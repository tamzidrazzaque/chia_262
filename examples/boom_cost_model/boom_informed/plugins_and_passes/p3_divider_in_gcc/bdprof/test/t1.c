#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
__attribute__((noinline)) unsigned long udiv64(unsigned long a, unsigned long d){return a/d;}
__attribute__((noinline)) long srem64(long a, long d){return a%d;}
__attribute__((noinline)) unsigned urem32(unsigned a, unsigned d){return a%d;}
__attribute__((noinline)) int sdiv32(int a, int d){return a/d;}
__attribute__((noinline)) unsigned c10(unsigned a){return a%10;}
int main(int argc,char**argv){
  FILE*f=fopen(argv[1],"w"); unsigned long s=0; uint64_t x=88172645463325252ull;
  for(int i=0;i<20000;i++){
    x^=x<<13;x^=x>>7;x^=x<<17; uint64_t a=x>>(x%64); x^=x<<13;x^=x>>7;x^=x<<17; uint64_t d=(x>>(x%64))|1;
    int op=i%4; uint64_t r;
    if(op==0) r=udiv64(a,d); else if(op==1) r=srem64((long)a,(long)d); else if(op==2) r=urem32(a,d); else r=sdiv32(a,d);
    fprintf(f,"%d %llu %llu\n",op,(unsigned long long)a,(unsigned long long)d); s+=r; s+=c10(a);
  }
  fclose(f); printf("%lu\n",s); return 0;}
