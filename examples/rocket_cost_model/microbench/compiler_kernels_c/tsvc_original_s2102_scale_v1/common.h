#ifndef TSVC_ORIGINAL_S2102_COMMON_H
#define TSVC_ORIGINAL_S2102_COMMON_H
#include <stdint.h>
#define LEN 32000
#define LEN2 256
/* 256 preserves the upstream 100*(ntimes/LEN2) == 100 sweeps. */
#define ntimes 256
extern float a[LEN], b[LEN], c[LEN], d[LEN], e[LEN];
extern float aa[LEN2][LEN2], bb[LEN2][LEN2], cc[LEN2][LEN2];
struct args_t { uint64_t c1, c2; };
static inline uint64_t read_cycle(void) {
#ifdef TSVC_HOST_CORRECTNESS
    static uint64_t stamp;
    return ++stamp; /* Host-only protocol stub; never used as timing data. */
#else
    uint64_t value;
    __asm__ volatile("fence iorw,iorw" ::: "memory");
    __asm__ volatile("csrr %0, cycle" : "=r"(value) :: "memory");
    return value;
#endif
}
#define BENCH_START(args) ((args)->c1 = read_cycle())
#define BENCH_STOP(args) ((args)->c2 = read_cycle())
int dummy(float[LEN], float[LEN], float[LEN], float[LEN], float[LEN],
          float[LEN2][LEN2], float[LEN2][LEN2], float[LEN2][LEN2], float);
int progress_init(void);
void progress(const char *phase);
void initialize_original_s2102(void);
void tsvc_original_s2102(struct args_t *args, int sweeps);
#endif
