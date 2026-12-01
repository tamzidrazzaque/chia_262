#include "kernels.h"

#if defined(__GNUC__)
#define NOINLINE __attribute__((noinline))
#else
#define NOINLINE
#endif

NOINLINE void
kernel_contiguous(const uint32_t * restrict src, uint32_t * restrict dst, size_t n, uint32_t offset)
{
  for (size_t i = 0; i < n; ++i)
    dst[i] = src[i] + offset;
}

NOINLINE void
kernel_indexed(const uint32_t * restrict src, const uint32_t * restrict indices, uint32_t * restrict dst,
               size_t n, uint32_t offset)
{
  for (size_t i = 0; i < n; ++i)
    dst[i] = src[indices[i]] + offset;
}

NOINLINE void
kernel_strided176(const uint32_t * restrict src, uint32_t * restrict dst, size_t n, uint32_t offset)
{
  for (size_t i = 0; i < n; ++i)
    dst[i] = src[i * SATURN_STRIDE_U32] + offset;
}
