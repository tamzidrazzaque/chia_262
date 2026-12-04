#include <stddef.h>

#define NOINLINE __attribute__((noinline))

/* The kernels live in their own translation unit so the scalar benchmark
   harness cannot be vectorized or inlined into the measured functions. */
#define DEFINE_ONE_LOAD(NAME, N, STRIDE_WORDS) \
  NOINLINE float NAME(float *restrict dst, const float *restrict src_a, \
                      const float *restrict src_b) { \
    (void)src_b; \
    for (size_t i = 0; i < (N); ++i) \
      dst[i * (STRIDE_WORDS)] = src_a[i * (STRIDE_WORDS)] + 13.0f; \
    return dst[((N) - 1) * (STRIDE_WORDS)]; \
  }

#define DEFINE_TWO_LOAD(NAME, N, STRIDE_WORDS) \
  NOINLINE float NAME(float *restrict dst, const float *restrict src_a, \
                      const float *restrict src_b) { \
    for (size_t i = 0; i < (N); ++i) \
      dst[i * (STRIDE_WORDS)] = src_a[i * (STRIDE_WORDS)] \
                                 + src_b[i * (STRIDE_WORDS)] + 13.0f; \
    return dst[((N) - 1) * (STRIDE_WORDS)]; \
  }

DEFINE_ONE_LOAD(stride64_one_n8, 8, 16)
DEFINE_ONE_LOAD(stride64_one_n16, 16, 16)
DEFINE_ONE_LOAD(stride64_one_n32, 32, 16)
DEFINE_ONE_LOAD(stride512_one_n8, 8, 128)
DEFINE_ONE_LOAD(stride512_one_n16, 16, 128)
DEFINE_ONE_LOAD(stride512_one_n32, 32, 128)
DEFINE_TWO_LOAD(stride64_two_n8, 8, 16)
DEFINE_TWO_LOAD(stride64_two_n16, 16, 16)
DEFINE_TWO_LOAD(stride64_two_n32, 32, 16)
