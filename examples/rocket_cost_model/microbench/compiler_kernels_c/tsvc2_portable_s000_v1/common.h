#ifndef TSVC_PORTABLE_S000_COMMON_H
#define TSVC_PORTABLE_S000_COMMON_H
#include <stdint.h>
#include <sys/time.h>
#ifndef TSVC_ITERATIONS
#define TSVC_ITERATIONS 10
#endif
#define iterations TSVC_ITERATIONS
#define LEN_1D 32000
#define LEN_2D 256
typedef float real_t;
struct args_t { struct timeval t1,t2; uint64_t c1,c2; void *arg_info; };
static inline uint64_t read_cycle(void) {
    uint64_t x;
    __asm__ volatile("fence rw,rw" ::: "memory");
    __asm__ volatile("csrr %0, cycle" : "=r"(x) :: "memory");
    return x;
}
#define BENCH_START(p) ((p)->c1 = read_cycle())
#define BENCH_STOP(p) ((p)->c2 = read_cycle())
int dummy(real_t[LEN_1D],real_t[LEN_1D],real_t[LEN_1D],real_t[LEN_1D],real_t[LEN_1D],real_t[LEN_2D][LEN_2D],real_t[LEN_2D][LEN_2D],real_t[LEN_2D][LEN_2D],real_t);
int initialise_arrays(const char *);
real_t calc_checksum(const char *);
void progress(const char *);
#endif
