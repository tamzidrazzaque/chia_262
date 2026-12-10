/* mb3_main.c (phase-2 kernels from code/mb3gen.py: P0 P15 P30 M10L M20L M20E A0 A30): bare-metal HPM harness for the brute-phase order microkernels (code/mbgen.py). For each kernel and each
   branch table (random taken p=1/4, and all-zero = never taken) runs a warm-up then a measured call and prints cycles,
   instret and the 6 HPM events (br mispredict, cfi, dtlb, flush, I$ miss, D$ miss). No workload data. */
typedef unsigned long long u64;
typedef long kf(int *, const unsigned char *, long, int *);
extern kf kP0, kP15, kP30, kM10L, kM20L, kM20E, kA0, kA30;
volatile u64 tohost __attribute__((section(".tohost"), aligned(64)));
volatile u64 fromhost __attribute__((section(".fromhost"), aligned(64)));
static volatile u64 sysbuf[8] __attribute__((aligned(64)));
static void htif_write(const char *s, u64 n) { sysbuf[0] = 64; sysbuf[1] = 1; sysbuf[2] = (u64)s; sysbuf[3] = n;
  __sync_synchronize(); fromhost = 0; tohost = (u64)sysbuf; while (fromhost == 0) { } fromhost = 0; __sync_synchronize(); }
static char line[4096]; static unsigned lp;
static void flush(void) { if (lp) { htif_write(line, lp); lp = 0; } }
static void ps(const char *s) { while (*s) { line[lp++] = *s++; if (lp > 4000) flush(); } }
static void pu(u64 v) { char t[24]; int i = 0; do { t[i++] = '0' + (char)(v % 10); v /= 10; } while (v); while (i) line[lp++] = t[--i]; }
static void nl(void) { line[lp++] = '\n'; if (lp > 3000) flush(); }
static inline u64 rdcycle(void) { u64 v; asm volatile("rdcycle %0" : "=r"(v)); return v; }
static inline u64 rdinstret(void) { u64 v; asm volatile("rdinstret %0" : "=r"(v)); return v; }
void *memset(void *d, int c, unsigned long n) { char *a = d; while (n--) *a++ = (char)c; return d; }
#define CSRR(r) ({ u64 _v; asm volatile("csrr %0, " #r : "=r"(_v)); _v; })
#define CSRW(r, v) asm volatile("csrw " #r ", %0" :: "r"((u64)(v)))
static const u64 hev[6] = {1 | 1 << 9, 1 | 1 << 10, 2 | 1 << 12, 1 | 1 << 11, 2 | 1 << 8, 2 | 1 << 9};
static inline void hrd(u64 *v) { v[0] = CSRR(mhpmcounter3); v[1] = CSRR(mhpmcounter4); v[2] = CSRR(mhpmcounter5);
  v[3] = CSRR(mhpmcounter6); v[4] = CSRR(mhpmcounter7); v[5] = CSRR(mhpmcounter8); }
#define NW 1000
#define NM 4000
static unsigned char rnd[2][NW + NM + 64];
static int buf[256] __attribute__((aligned(64)));
int main(void) {
  CSRW(mhpmevent3, hev[0]); CSRW(mhpmevent4, hev[1]); CSRW(mhpmevent5, hev[2]);
  CSRW(mhpmevent6, hev[3]); CSRW(mhpmevent7, hev[4]); CSRW(mhpmevent8, hev[5]); CSRW(mcountinhibit, 0);
  u64 x = 88172645463325252ull;
  for (int i = 0; i < NW + NM + 64; i++) { x ^= x << 13; x ^= x >> 7; x ^= x << 17; rnd[0][i] = (x & 3) == 0; rnd[1][i] = 0; }
  kf *K[8] = {kP0, kP15, kP30, kM10L, kM20L, kM20E, kA0, kA30};
  const char *nm[8] = {"P0", "P15", "P30", "M10L", "M20L", "M20E", "A0", "A30"};
  ps("MB-BEGIN\n");
  for (int t = 0; t < 2; t++) for (int k = 0; k < 8; k++) {
    const unsigned char *arg = k >= 6 ? (const unsigned char *)(long)(t ? 0 : 3) : rnd[t];
    K[k](buf, k >= 6 ? arg : rnd[t], NW, buf);
    u64 h0[6], h1[6]; hrd(h0); u64 c0 = rdcycle(), i0 = rdinstret();
    long r = K[k](buf, k >= 6 ? arg : rnd[t] + NW, NM, buf);
    u64 i1 = rdinstret(), c1 = rdcycle(); hrd(h1);
    ps("MB k="); ps(nm[k]); ps(t ? " tbl=zero" : " tbl=rand"); ps(" n="); pu(NM); ps(" cyc="); pu(c1 - c0); ps(" ins="); pu(i1 - i0);
    ps(" taken="); pu((u64)r); ps(" hpm="); for (int e = 0; e < 6; e++) { pu(h1[e] - h0[e]); ps(e < 5 ? "," : ""); } nl();
  }
  ps("MB-END\n"); flush(); return 0;
}
