#include <stddef.h>
void indexed_load(float *restrict out, const float *restrict in, const unsigned *restrict idx, size_t n) {
  for (size_t i=0;i<n;i++) out[i]=in[idx[i]];
}
void indexed_store(float *restrict out, const float *restrict in, const unsigned *restrict idx, size_t n) {
  for (size_t i=0;i<n;i++) out[idx[i]]=in[i];
}
void strided_load(float *restrict out, const float *restrict in, size_t n, size_t stride) {
  for (size_t i=0;i<n;i++) out[i]=in[i*stride];
}
void pair_field_load(float *restrict out, const float *restrict in, size_t n) {
  for (size_t i=0;i<n;i++) out[i]=in[2*i+1];
}
void pair_field_store(float *restrict out, const float *restrict in, size_t n) {
  for (size_t i=0;i<n;i++) out[2*i+1]=in[i];
}
