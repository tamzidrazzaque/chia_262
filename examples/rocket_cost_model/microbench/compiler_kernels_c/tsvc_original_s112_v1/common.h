#ifndef TSVC_ORIGINAL_S112_COMMON_H
#define TSVC_ORIGINAL_S112_COMMON_H
#include <stdint.h>
#ifndef TSVC_ITERATIONS
#define TSVC_ITERATIONS 10
#endif
#define LEN 32000
#define LEN2 256
#define ntimes TSVC_ITERATIONS
extern float a[LEN], b[LEN], c[LEN], d[LEN], e[LEN];
extern float aa[LEN2][LEN2], bb[LEN2][LEN2], cc[LEN2][LEN2];
struct args_t { uint64_t c1, c2; };
static inline uint64_t read_cycle(void) {
    uint64_t value;
    __asm__ volatile("fence iorw,iorw" ::: "memory");
    __asm__ volatile("csrr %0, cycle" : "=r"(value) :: "memory");
    return value;
}
#define BENCH_START(args) ((args)->c1 = read_cycle())
#define BENCH_STOP(args) ((args)->c2 = read_cycle())
int dummy(float[LEN], float[LEN], float[LEN], float[LEN], float[LEN],
          float[LEN2][LEN2], float[LEN2][LEN2], float[LEN2][LEN2], float);
void initialize_original_s112(void);
void progress(const char *phase);
#endif
