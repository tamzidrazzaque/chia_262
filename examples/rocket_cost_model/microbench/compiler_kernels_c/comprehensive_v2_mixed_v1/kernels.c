#include "kernels.h"

#define NOINLINE __attribute__((noinline, noclone))
extern int tsvc_s112_dummy(float *, float *, float *, float *, float *,
                            float *, float *, float *, double);

_Alignas(64) float fp_a[FP_DIV_N], fp_b[FP_DIV_N], fp_out[FP_DIV_N];
_Alignas(64) float contig_a[CONTIG_N], contig_b[CONTIG_N], contig_out[CONTIG_N];
_Alignas(64) float stride_src[STRIDED_N], stride_dst[STRIDED_N * STRIDED_FLOATS];
_Alignas(64) float index_src[INDEXED_N], index_bias[INDEXED_N], index_out[INDEXED_N];
unsigned index_map[INDEXED_N];
_Alignas(64) float reduction_src[REDUCTION_N], reduction_out;
_Alignas(64) float tsvc_s112_a[TSVC_S112_LEN], tsvc_s112_b[TSVC_S112_LEN];

void
kernels_init(void)
{
  for (unsigned i = 0; i < FP_DIV_N; ++i)
    {
      fp_a[i] = (float)((i % 31) + 3) / (float)((i % 7) + 1);
      fp_b[i] = (float)((i % 13) + 2) / (float)((i % 5) + 1);
      fp_out[i] = -999.0f;
    }
  for (unsigned i = 0; i < CONTIG_N; ++i)
    {
      contig_a[i] = (float)(i * 3 + 1);
      contig_b[i] = (float)(i * 5 + 2);
      contig_out[i] = -999.0f;
    }
  for (unsigned i = 0; i < STRIDED_N * STRIDED_FLOATS; ++i)
    stride_dst[i] = -999.0f;
  for (unsigned i = 0; i < STRIDED_N; ++i)
    stride_src[i] = (float)(i * 7 + 4);
  for (unsigned i = 0; i < INDEXED_N; ++i)
    {
      index_src[i] = (float)(i * 2 + 3);
      index_bias[i] = (float)(i + 1);
      index_map[i] = (i * 17 + 11) % INDEXED_N;
      index_out[i] = -999.0f;
      reduction_src[i] = (float)((i % 9) + 1) * 0.25f;
    }
  reduction_out = -999.0f;
  tsvc_s112_reset();
}

void
tsvc_s112_reset(void)
{
  for (int i = 0; i < TSVC_S112_LEN; ++i)
    {
      tsvc_s112_a[i] = 1.0f;
      float value = 1.0f / (float)((i + 1) * (i + 1));
      tsvc_s112_b[i] = value;
    }
}

NOINLINE void
kernel_fpdiv(void)
{
  for (unsigned i = 0; i < FP_DIV_N; ++i)
    fp_out[i] = fp_a[i] / fp_b[i];
}

NOINLINE void
kernel_contiguous_store(void)
{
  for (unsigned i = 0; i < CONTIG_N; ++i)
    contig_out[i] = contig_a[i] + contig_b[i];
}

NOINLINE void
kernel_stride176_store(void)
{
  for (unsigned i = 0; i < STRIDED_N; ++i)
    stride_dst[i * STRIDED_FLOATS] = stride_src[i] + 1.0f;
}

NOINLINE void
kernel_indexed_gather(void)
{
  for (unsigned i = 0; i < INDEXED_N; ++i)
    index_out[i] = index_src[index_map[i]] + index_bias[i];
}

NOINLINE void
kernel_reduction(void)
{
  float sum = 0.0f;
  for (unsigned i = 0; i < REDUCTION_N; ++i)
    sum += reduction_src[i];
  reduction_out = sum;
}

/* Original portable TSVC s112 loop body and descending traversal. */
NOINLINE void
kernel_tsvc_s112(void)
{
  for (int nl = 0; nl < 3 * TSVC_ITERATIONS; ++nl)
    {
      for (int i = TSVC_S112_LEN - 2; i >= 0; --i)
        tsvc_s112_a[i + 1] = tsvc_s112_a[i] + tsvc_s112_b[i];
      tsvc_s112_dummy(tsvc_s112_a, tsvc_s112_b, tsvc_s112_a,
                      tsvc_s112_b, tsvc_s112_a, tsvc_s112_b,
                      tsvc_s112_a, tsvc_s112_b, 0.0);
    }
}
