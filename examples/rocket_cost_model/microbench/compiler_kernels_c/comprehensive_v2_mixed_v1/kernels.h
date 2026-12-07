#ifndef SATURN_COMPREHENSIVE_V2_MIXED_KERNELS_H
#define SATURN_COMPREHENSIVE_V2_MIXED_KERNELS_H

enum {
  FP_DIV_N = 257,
  CONTIG_N = 32,
  STRIDED_N = 24,
  STRIDED_FLOATS = 44,
  INDEXED_N = 64,
  REDUCTION_N = 64,
  TSVC_S112_LEN = 32000,
  TSVC_ITERATIONS = 10
};

extern float fp_a[FP_DIV_N], fp_b[FP_DIV_N], fp_out[FP_DIV_N];
extern float contig_a[CONTIG_N], contig_b[CONTIG_N], contig_out[CONTIG_N];
extern float stride_src[STRIDED_N], stride_dst[STRIDED_N * STRIDED_FLOATS];
extern float index_src[INDEXED_N], index_bias[INDEXED_N], index_out[INDEXED_N];
extern unsigned index_map[INDEXED_N];
extern float reduction_src[REDUCTION_N], reduction_out;
extern float tsvc_s112_a[TSVC_S112_LEN], tsvc_s112_b[TSVC_S112_LEN];

void kernels_init(void);
void kernel_fpdiv(void);
void kernel_contiguous_store(void);
void kernel_stride176_store(void);
void kernel_indexed_gather(void);
void kernel_reduction(void);
void tsvc_s112_reset(void);
void kernel_tsvc_s112(void);

#endif
