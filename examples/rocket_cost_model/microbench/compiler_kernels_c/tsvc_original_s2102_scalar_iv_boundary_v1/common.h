#ifndef TSVC_ORIGINAL_S2102_SCALAR_IV_BOUNDARY_COMMON_H
#define TSVC_ORIGINAL_S2102_SCALAR_IV_BOUNDARY_COMMON_H
#include <stdint.h>
#define LEN 32000
#ifndef LEN2
#define LEN2 23
#endif
extern float a[LEN], b[LEN], c[LEN], d[LEN], e[LEN];
extern float aa[LEN2][LEN2], bb[LEN2][LEN2], cc[LEN2][LEN2];
void progress(const char *phase);
int progress_init(void);
void initialize_original_s2102(void);
int dummy(float[LEN], float[LEN], float[LEN], float[LEN], float[LEN],
          float[LEN2][LEN2], float[LEN2][LEN2], float[LEN2][LEN2], float);
void tsvc_original_s2102(int sweeps);
static inline uint64_t ordered_rdcycle(void) {
    uint64_t value;
    __asm__ volatile("fence iorw,iorw\n\tcsrr %0, cycle\n\tfence iorw,iorw"
                     : "=r"(value) : : "memory");
    return value;
}
#endif
