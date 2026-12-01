#include <stddef.h>
#include <stdint.h>
#define NOINLINE __attribute__((noinline))

NOINLINE void reverse4(const uint32_t *restrict src, uint32_t *restrict dst, size_t n) {
  for (size_t i = 0; i < n; i += 4) {
    dst[i] = src[i + 3]; dst[i + 1] = src[i + 2];
    dst[i + 2] = src[i + 1]; dst[i + 3] = src[i];
  }
}
NOINLINE void rotate4(const uint32_t *restrict src, uint32_t *restrict dst, size_t n) {
  for (size_t i = 0; i < n; i += 4) {
    dst[i] = src[i + 1]; dst[i + 1] = src[i + 2];
    dst[i + 2] = src[i + 3]; dst[i + 3] = src[i];
  }
}
NOINLINE void swap_adjacent(const uint32_t *restrict src, uint32_t *restrict dst, size_t n) {
  for (size_t i = 0; i < n; i += 4) {
    dst[i] = src[i + 1]; dst[i + 1] = src[i];
    dst[i + 2] = src[i + 3]; dst[i + 3] = src[i + 2];
  }
}
NOINLINE void interleave4(const uint32_t *restrict a, const uint32_t *restrict b,
                          uint32_t *restrict dst, size_t n) {
  for (size_t i = 0; i < n; i += 4) {
    dst[2*i] = a[i]; dst[2*i+1] = b[i];
    dst[2*i+2] = a[i+1]; dst[2*i+3] = b[i+1];
    dst[2*i+4] = a[i+2]; dst[2*i+5] = b[i+2];
    dst[2*i+6] = a[i+3]; dst[2*i+7] = b[i+3];
  }
}
NOINLINE void reduce4(const uint32_t *restrict src, uint32_t *restrict dst, size_t n) {
  for (size_t i = 0; i < n; i += 4)
    dst[i/4] = src[i] + src[i+1] + src[i+2] + src[i+3];
}
