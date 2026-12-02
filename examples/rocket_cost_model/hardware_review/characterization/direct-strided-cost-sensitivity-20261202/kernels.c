#include <stddef.h>
#include <stdint.h>
#define NOINLINE __attribute__((noinline))
#define DEFINE_DIRECT_STORE(N) \
NOINLINE void direct_store_n##N(float * restrict dst) { \
  for (size_t i = 0; i < (N); ++i) dst[i * 256] = 1.0f; \
}
#define DEFINE_STRIDED_RW(N) \
NOINLINE void strided_rw176_n##N(const uint32_t * restrict src, uint32_t * restrict dst, uint32_t offset) { \
  for (size_t i = 0; i < (N); ++i) dst[i * 44] = src[i * 44] + offset; \
}
#define DEFINE_CONTIG_RW(N) \
NOINLINE void contiguous_rw_n##N(const uint32_t * restrict src, uint32_t * restrict dst, uint32_t offset) { \
  for (size_t i = 0; i < (N); ++i) dst[i] = src[i] + offset; \
}
#define DEFINE_ALL(N) DEFINE_DIRECT_STORE(N) DEFINE_STRIDED_RW(N) DEFINE_CONTIG_RW(N)
DEFINE_ALL(8)
DEFINE_ALL(32)
DEFINE_ALL(256)
