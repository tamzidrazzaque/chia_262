/* Bare-metal stubs so libgfortran's reshape_i4.o / reshape_packed.o (extracted unchanged from the GCC 15.1 toolchain's
   libgfortran.a) link into the RTL kernels: a fixed-slot malloc/free for small temporaries and fatal-error stubs. */
typedef unsigned long size_t;
char _gfortrani_compile_options[512];
#define NSLOT 64
#define SLOT 8192
static char pool[NSLOT][SLOT] __attribute__((aligned(64)));
static unsigned char used[NSLOT];
extern volatile unsigned long long tohost;
static void die(void) { tohost = (3 << 1) | 1; for (;;) { } }
void abort(void) { die(); }
void _gfortrani_runtime_error(const char *m, ...) { (void)m; die(); }
void *malloc(size_t n) { if (n > SLOT) die(); for (int i = 0; i < NSLOT; i++) if (!used[i]) { used[i] = 1; return pool[i]; } die(); return 0; }
void free(void *p) { if (!p) return; long i = ((char *)p - &pool[0][0]) / SLOT; if (i >= 0 && i < NSLOT) used[i] = 0; }
void *_gfortrani_xmallocarray(size_t a, size_t b) { return malloc(a * b ? a * b : 1); }
void *_gfortrani_xmalloc(size_t n) { return malloc(n ? n : 1); }

/* Minimal _gfortran_reshape_4 (GCC 15 array-descriptor ABI) for the no-PAD, no-ORDER case: copies SOURCE in array-element
   order into RET (allocated if needed).  Replaces libgfortran's reshape_i4.o, whose medlow HI20 relocations cannot reach
   the 0x80000000 bare-metal DRAM base.  Same work for every compiler variant (compiled by the fixed harness compiler). */
typedef long idx_t;
typedef struct { idx_t stride, lb, ub; } gdim_t;
typedef struct { void *base; unsigned long offset; unsigned long elem_len; int version; signed char rank, type;
                 short attr; idx_t span; gdim_t dim[7]; } gdesc_t;
void _gfortran_reshape_4(gdesc_t *ret, gdesc_t *src, gdesc_t *shape, gdesc_t *pad, gdesc_t *order) {
  if (pad || order) die();
  int rr = (int)(shape->dim[0].ub - shape->dim[0].lb + 1), sr = src->rank;
  idx_t sh = shape->dim[0].stride ? shape->dim[0].stride : 1;
  if (!ret->base) {
    idx_t n = 1;
    for (int d = 0; d < rr; d++) { idx_t e = ((idx_t *)shape->base)[d * sh]; ret->dim[d].stride = n; ret->dim[d].lb = 0;
      ret->dim[d].ub = e - 1; n *= e; }
    ret->base = malloc((size_t)(n * 4)); ret->offset = 0;
  }
  idx_t rc[7] = {0}, sc[7] = {0}, re[7], se[7], tot = 1;
  for (int d = 0; d < rr; d++) { re[d] = ret->dim[d].ub - ret->dim[d].lb + 1; tot *= re[d]; }
  for (int d = 0; d < sr; d++) se[d] = src->dim[d].ub - src->dim[d].lb + 1;
  int *rb = ret->base, *sb = src->base;
  for (idx_t k = 0; k < tot; k++) {
    idx_t ro = 0, so = 0;
    for (int d = 0; d < rr; d++) ro += rc[d] * ret->dim[d].stride;
    for (int d = 0; d < sr; d++) so += sc[d] * src->dim[d].stride;
    rb[ro] = sb[so];
    for (int d = 0; d < rr && ++rc[d] == re[d]; d++) rc[d] = 0;
    for (int d = 0; d < sr && ++sc[d] == se[d]; d++) sc[d] = 0;
  }
}
