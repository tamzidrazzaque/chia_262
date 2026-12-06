#include <stddef.h>
#include <stdint.h>
__attribute__((noinline)) void native_index_load(float *restrict out, const float *restrict in, const uint32_t *restrict index, unsigned n) { for (unsigned i=0;i<n;i++) out[i]=in[index[i]]; }
__attribute__((noinline)) void scalar_stride_load(float *restrict out, const float *restrict in, unsigned n, unsigned stride) { for (unsigned i=0;i<n;i++) out[i]=in[(size_t)i*stride]; }
__attribute__((noinline)) void scaled_index_load(float *restrict out, const float *restrict in, const uint32_t *restrict index, unsigned n, unsigned scale) { for (unsigned i=0;i<n;i++) out[i]=in[index[i]*scale]; }
