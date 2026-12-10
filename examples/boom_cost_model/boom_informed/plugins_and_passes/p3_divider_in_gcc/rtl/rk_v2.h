/* rtl-kernels common header v2: also counts branch mispredicts / resolved branches (BOOM HPM event set 1).
   Kernels are written from scratch; they mimic only the computational pattern of the SPEC sites (no SPEC code). */
#ifndef RK_H
#define RK_H
#include <stdint.h>
#include <stddef.h>
typedef uint64_t u64;
typedef int64_t s64;
typedef uint32_t u32;
typedef int32_t s32;
#define RK_CAT2(a, b) a##b
#define RK_CAT(a, b) RK_CAT2(a, b)
#ifndef PFX
#define PFX x_
#endif
#define F(n) RK_CAT(PFX, n)
#ifdef __riscv
static inline u64 rk_cyc(void) { u64 v; __asm__ volatile("rdcycle %0" : "=r"(v)::"memory"); return v; }
static inline u64 rk_ins(void) { u64 v; __asm__ volatile("rdinstret %0" : "=r"(v)::"memory"); return v; }
static inline u64 rk_hpm3(void) { u64 v; __asm__ volatile("csrr %0, mhpmcounter3" : "=r"(v)::"memory"); return v; }
static inline u64 rk_hpm4(void) { u64 v; __asm__ volatile("csrr %0, mhpmcounter4" : "=r"(v)::"memory"); return v; }
#else
static inline u64 rk_cyc(void) { return 0; }
static inline u64 rk_ins(void) { return 0; }
static inline u64 rk_hpm3(void) { return 0; }
static inline u64 rk_hpm4(void) { return 0; }
#endif
/* tm[0]=cycles tm[1]=instret tm[2]=branch mispredicts tm[3]=branches resolved */
#define TSTART(tm) do { (tm)[2] = rk_hpm3(); (tm)[3] = rk_hpm4(); (tm)[0] = rk_cyc(); (tm)[1] = rk_ins(); } while (0)
#define TSTOP(tm)  do { u64 i_ = rk_ins(); u64 c_ = rk_cyc(); u64 m_ = rk_hpm3(); u64 b_ = rk_hpm4(); \
  (tm)[1] = i_ - (tm)[1]; (tm)[0] = c_ - (tm)[0]; (tm)[2] = m_ - (tm)[2]; (tm)[3] = b_ - (tm)[3]; } while (0)
void rk_data_init(void);
#endif
