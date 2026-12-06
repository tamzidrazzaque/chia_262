#include <stddef.h>

#define NOINLINE __attribute__((noinline))

#define DEFINE_ONE_LOAD(NAME, STRIDE_WORDS) \
  NOINLINE float NAME(float *restrict dst, const float *restrict src_a, \
                      const float *restrict src_b) { \
    (void)src_b; \
    for (size_t i = 0; i < 24; ++i) \
      dst[i * (STRIDE_WORDS)] = src_a[i * (STRIDE_WORDS)] + 13.0f; \
    return dst[23 * (STRIDE_WORDS)]; \
  }

#define DEFINE_TWO_LOAD(NAME, STRIDE_WORDS) \
  NOINLINE float NAME(float *restrict dst, const float *restrict src_a, \
                      const float *restrict src_b) { \
    for (size_t i = 0; i < 24; ++i) \
      dst[i * (STRIDE_WORDS)] = src_a[i * (STRIDE_WORDS)] \
                                 + src_b[i * (STRIDE_WORDS)] + 13.0f; \
    return dst[23 * (STRIDE_WORDS)]; \
  }

DEFINE_ONE_LOAD(stride64_one_n24, 16)
DEFINE_ONE_LOAD(stride512_one_n24, 128)
DEFINE_TWO_LOAD(stride64_two_n24, 16)
DEFINE_TWO_LOAD(stride512_two_n24, 128)
