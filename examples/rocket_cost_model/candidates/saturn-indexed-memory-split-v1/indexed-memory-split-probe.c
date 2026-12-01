#include <stddef.h>

struct pair_f32 { float x, y; };

__attribute__((noinline))
void indexed_load(float *restrict out, const float *restrict in,
                  const unsigned *restrict idx, size_t n) {
  for (size_t i=0;i<n;i++) out[i]=in[idx[i]];
}
__attribute__((noinline))
void indexed_store(float *restrict out, const float *restrict in,
                   const unsigned *restrict idx, size_t n) {
  for (size_t i=0;i<n;i++) out[idx[i]]=in[i];
}
__attribute__((noinline))
void indexed_masked_load(float *restrict out, const float *restrict in,
                         const unsigned *restrict idx,
                         const unsigned char *restrict enabled, size_t n) {
  for (size_t i=0;i<n;i++)
    if (enabled[i]) out[i]=in[idx[i]];
}
__attribute__((noinline))
void strided_load(float *restrict out, const float *restrict in,
                  size_t n, size_t stride) {
  for (size_t i=0;i<n;i++) out[i]=in[i*stride];
}
__attribute__((noinline))
void segment_pair_load(float *restrict x, float *restrict y,
                       const struct pair_f32 *restrict in, size_t n) {
  for (size_t i=0;i<n;i++) { x[i]=in[i].x; y[i]=in[i].y; }
}
__attribute__((noinline))
void segment_pair_store(struct pair_f32 *restrict out,
                        const float *restrict x, const float *restrict y,
                        size_t n) {
  for (size_t i=0;i<n;i++) { out[i].x=x[i]; out[i].y=y[i]; }
}

int main(void) {
  enum { N=13 };
  float input[2*N], expected[N], out[N], store[N], x[N], y[N];
  float masked[N];
  unsigned idx[N];
  unsigned char enabled[N];
  struct pair_f32 pairs[N], pair_out[N];
  for (size_t i=0;i<2*N;i++) input[i]=(float)(i+1);
  for (size_t i=0;i<N;i++) {
    idx[i]=(unsigned)(N-1-i);
    expected[i]=input[idx[i]];
    enabled[i]=(unsigned char)(i%2);
    masked[i]=-7.0f;
    x[i]=(float)(i+2); y[i]=(float)(2*i+3);
    pairs[i].x=(float)(i+10); pairs[i].y=(float)(i+20);
  }
  indexed_load(out,input,idx,N);
  for (size_t i=0;i<N;i++) if (out[i]!=expected[i]) return 1;
  indexed_store(store,input,idx,N);
  for (size_t i=0;i<N;i++) if (store[idx[i]]!=input[i]) return 2;
  indexed_masked_load(masked,input,idx,enabled,N);
  for (size_t i=0;i<N;i++)
    if (masked[i]!=(enabled[i] ? expected[i] : -7.0f)) return 3;
  strided_load(out,input,N,2);
  for (size_t i=0;i<N;i++) if (out[i]!=input[2*i]) return 4;
  segment_pair_load(x,y,pairs,N);
  for (size_t i=0;i<N;i++)
    if (x[i]!=pairs[i].x || y[i]!=pairs[i].y) return 5;
  segment_pair_store(pair_out,x,y,N);
  for (size_t i=0;i<N;i++)
    if (pair_out[i].x!=x[i] || pair_out[i].y!=y[i]) return 6;
  return 0;
}
