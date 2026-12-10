/* rtl-kernels driver v2 (fresh operands): for each (entry, variant): warmup call on slice 0, then KM_P-1 timed
   calls on slices 1..KM_P-1 (operands never seen before by the predictor). Checks each call against the host
   checksum of its slice. Prints cycles, instret, mispredicts, branches per timed call. */
#include "rk.h"
#include "km.h"
typedef struct { const char *k; const char *v; u64 (*fn)(u64 *); u64 expect[KM_P]; } ent_t;
extern const ent_t RK_TAB[];
extern const unsigned RK_N;
extern const char RK_GROUP[];
unsigned km_slice;
volatile u64 tohost __attribute__((section(".tohost"), aligned(64)));
volatile u64 fromhost __attribute__((section(".fromhost"), aligned(64)));
static volatile u64 sysbuf[8] __attribute__((aligned(64)));
void *memcpy(void *d, const void *s, size_t n) { char *a = d; const char *b = s; while (n--) *a++ = *b++; return d; }
void *memset(void *d, int c, size_t n) { char *a = d; while (n--) *a++ = (char)c; return d; }
static void htif_write(const char *s, u64 n) {
  sysbuf[0] = 64; sysbuf[1] = 1; sysbuf[2] = (u64)s; sysbuf[3] = n;
  __sync_synchronize(); fromhost = 0; tohost = (u64)sysbuf; while (fromhost == 0) {} fromhost = 0; __sync_synchronize();
}
static char line[8192];
static u32 lp;
static void ps(const char *s) { while (*s && lp < sizeof(line) - 2) line[lp++] = *s++; }
static void pu(u64 v) { char t[24]; int i = 0; do { t[i++] = '0' + (char)(v % 10); v /= 10; } while (v); while (i && lp < sizeof(line) - 2) line[lp++] = t[--i]; }
static void drain(void) { if (lp) { htif_write(line, lp); lp = 0; } }
static void nl(void) { line[lp++] = '\n'; if (lp > 6000) drain(); }
int main(void) {
  unsigned pass = 0, fail = 0;
  __asm__ volatile("csrw mhpmevent3, %0" :: "r"(0x201UL));   /* set 1, bit 1: branch misprediction */
  __asm__ volatile("csrw mhpmevent4, %0" :: "r"(0x1001UL));  /* set 1, bit 4: branch resolved */
  u64 t0 = rk_cyc();
  rk_data_init();
  ps("RK-BEGIN group="); ps(RK_GROUP); ps(" n="); pu(RK_N); ps(" slices="); pu(KM_P); nl(); drain();
  for (unsigned e = 0; e < RK_N; e++) {
    const ent_t *E = &RK_TAB[e];
    u64 tm[4], r[KM_P][4]; int ok = 1;
    for (unsigned c = 0; c < KM_P; c++) {
      km_slice = c; u64 s = E->fn(tm); if (s != E->expect[c]) ok = 0;
      for (int j = 0; j < 4; j++) r[c][j] = tm[j];
    }
    if (ok) pass++; else fail++;
    ps("RK k="); ps(E->k); ps(" v="); ps(E->v);
    static const char *nm[4] = {" cyc=", " ins=", " mp=", " br="};
    for (int j = 0; j < 4; j++) { ps(nm[j]); for (unsigned c = 0; c < KM_P; c++) { if (c) ps(","); pu(r[c][j]); } }
    ps(" ok="); pu(ok); nl();
  }
  ps("RK-END group="); ps(RK_GROUP); ps(" pass="); pu(pass); ps(" fail="); pu(fail); ps(" total_cycles="); pu(rk_cyc() - t0); nl();
  drain();
  return fail ? 2 : 0;
}
