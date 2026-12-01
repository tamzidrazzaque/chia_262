#include <stddef.h>
#include <stdint.h>

#define NOINLINE __attribute__((noinline))
#define STRIDE_U32 44

/* Compile-time trip counts expose vectorizer profitability cutoffs. This
   load-and-store both use the NAB-like 176-byte stride. */
#define DEFINE_FIXED_STRIDED_KERNEL(N) \
  NOINLINE void kernel_strided_rw_n##N (const uint32_t * restrict src, \
                                         uint32_t * restrict dst, \
                                         uint32_t offset) \
  { \
    for (size_t i = 0; i < (N); ++i) \
      dst[i * STRIDE_U32] = src[i * STRIDE_U32] + offset; \
  }

DEFINE_FIXED_STRIDED_KERNEL(1)
DEFINE_FIXED_STRIDED_KERNEL(2)
DEFINE_FIXED_STRIDED_KERNEL(4)
DEFINE_FIXED_STRIDED_KERNEL(8)
DEFINE_FIXED_STRIDED_KERNEL(16)
