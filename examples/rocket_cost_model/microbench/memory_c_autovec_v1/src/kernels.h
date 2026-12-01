#ifndef SATURN_MEMORY_KERNELS_H
#define SATURN_MEMORY_KERNELS_H
#include <stddef.h>
#include <stdint.h>

#define SATURN_STRIDE_BYTES 176u
#define SATURN_STRIDE_U32 (SATURN_STRIDE_BYTES / sizeof(uint32_t))

void kernel_contiguous(const uint32_t * restrict src, uint32_t * restrict dst, size_t n, uint32_t offset);
void kernel_indexed(const uint32_t * restrict src, const uint32_t * restrict indices, uint32_t * restrict dst,
                    size_t n, uint32_t offset);
void kernel_strided176(const uint32_t * restrict src, uint32_t * restrict dst, size_t n, uint32_t offset);

#endif
