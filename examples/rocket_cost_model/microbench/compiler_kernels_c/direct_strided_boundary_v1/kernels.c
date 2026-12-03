#include <stddef.h>
#include <stdint.h>

#define NOINLINE __attribute__((noinline))
#define STORE_WORD UINT32_C(0x13579bdf)

/* The 256-word stride is 1024 bytes, matching the s2102 access distance. */
#define DEFINE_DIRECT_STORE(N) \
  NOINLINE uint32_t direct_store_n##N(uint32_t *restrict dst, \
                                      const uint32_t *restrict src, \
                                      uint32_t offset) { \
    (void)src; \
    uint32_t value = STORE_WORD + offset; \
    for (size_t i = 0; i < (N); ++i) \
      dst[i * 256] = value; \
    return dst[(N - 1) * 256]; \
  }

/* 44 uint32 elements is exactly a 176-byte source/destination stride. */
#define DEFINE_RW176(N) \
  NOINLINE uint32_t rw176_n##N(uint32_t *restrict dst, \
                               const uint32_t *restrict src, \
                               uint32_t offset) { \
    for (size_t i = 0; i < (N); ++i) \
      dst[i * 44] = src[i * 44] + offset; \
    return dst[(N - 1) * 44]; \
  }

#define DEFINE_N(N) DEFINE_DIRECT_STORE(N) DEFINE_RW176(N)
DEFINE_N(8)
DEFINE_N(16)
DEFINE_N(32)
