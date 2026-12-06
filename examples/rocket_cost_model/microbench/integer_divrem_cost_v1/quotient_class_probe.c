#include <inttypes.h>
#include <stdint.h>
#include <string.h>
#ifndef N
#define N 12
#endif
#define C 5
#define NOIPA __attribute__((noipa,noinline))
static uint32_t a32[C][N], b32[C][N], out32[N];
static uint64_t a64[C][N], b64[C][N], out64[N];
NOIPA static void div32(uint32_t * restrict y, const uint32_t * restrict a, const uint32_t * restrict b) { for (unsigned i=0;i<N;i++) y[i]=a[i]/b[i]; }
NOIPA static void rem32(uint32_t * restrict y, const uint32_t * restrict a, const uint32_t * restrict b) { for (unsigned i=0;i<N;i++) y[i]=a[i]%b[i]; }
NOIPA static void div64(uint64_t * restrict y, const uint64_t * restrict a, const uint64_t * restrict b) { for (unsigned i=0;i<N;i++) y[i]=a[i]/b[i]; }
NOIPA static void rem64(uint64_t * restrict y, const uint64_t * restrict a, const uint64_t * restrict b) { for (unsigned i=0;i<N;i++) y[i]=a[i]%b[i]; }
int main(void) {
  const uint32_t d32[C]={0xc0000000u,0x70000000u,0x00800000u,0x00008000u,0x00000080u};
  const uint64_t d64[C]={UINT64_C(0xc000000000000000),UINT64_C(0x7000000000000000),UINT64_C(0x0080000000000000),UINT64_C(0x0000800000000000),UINT64_C(0x0000008000000000)};
  uint64_t checksum=0;
  for(unsigned c=0;c<C;c++) for(unsigned i=0;i<N;i++) {
    uint32_t a=(uint32_t)(UINT32_C(0x80000000)+i*97u);
    uint64_t b=(uint64_t)(UINT64_C(0x8000000000000000)+i*UINT64_C(1000003));
    a32[c][i]=a; b32[c][i]=d32[c];
    a64[c][i]=b; b64[c][i]=d64[c];
  }
  for(unsigned c=0;c<C;c++) {
    div32(out32,a32[c],b32[c]); for(unsigned i=0;i<N;i++){if(out32[i]!=a32[c][i]/b32[c][i])return 11;checksum+=out32[i];}
    rem32(out32,a32[c],b32[c]); for(unsigned i=0;i<N;i++){if(out32[i]!=a32[c][i]%b32[c][i])return 12;checksum+=out32[i];}
    div64(out64,a64[c],b64[c]); for(unsigned i=0;i<N;i++){if(out64[i]!=a64[c][i]/b64[c][i])return 13;checksum+=out64[i];}
    rem64(out64,a64[c],b64[c]); for(unsigned i=0;i<N;i++){if(out64[i]!=a64[c][i]%b64[c][i])return 14;checksum+=out64[i];}
  }
  (void)checksum;
  return 0;
}
