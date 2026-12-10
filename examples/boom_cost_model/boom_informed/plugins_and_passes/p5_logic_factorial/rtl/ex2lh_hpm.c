/* p5-logic-factorial HPM variant of the p3-anish-ablation RTL harness (adds BOOM v3 HPM event counts per record:
   mhpmevent3..8 = br mispredict, cfi target mispredict, DTLB miss, flush, I$ miss, D$ miss; same encodings as
   p3-rtl-spec-sampling stub_hpm). Original: for an externally compiled solver kernel (fixed compiler for all variants).
   State records: LS[k][0..80] = 9x9 grid (column-major ints), LS[k][81] = key.  Pass 0 = warm-up over the first NWARM
   records, pass 1 = measured over records NWARM..NLS-1 (all records if NWARM == 0).  Per record prints cycles/instret (rdcycle/rdinstret) and a checksum
   of the kernel outputs, so every variant can be checked for identical results.  No workload data in this file. */
typedef unsigned long long u64;
extern const int NLS, NWARM;
extern const int LS[][82];
extern void run_logic(const int *p, const int *key, int *pout, int *cmp, int *bck);

volatile u64 tohost __attribute__((section(".tohost"), aligned(64)));
volatile u64 fromhost __attribute__((section(".fromhost"), aligned(64)));
static volatile u64 sysbuf[8] __attribute__((aligned(64)));
static void htif_write(const char *s, u64 n) {
  sysbuf[0] = 64; sysbuf[1] = 1; sysbuf[2] = (u64)s; sysbuf[3] = n;
  __sync_synchronize(); fromhost = 0; tohost = (u64)sysbuf;
  while (fromhost == 0) { }
  fromhost = 0; __sync_synchronize();
}
static char line[4096]; static unsigned lp;
static void flush(void) { if (lp) { htif_write(line, lp); lp = 0; } }
static void ps(const char *s) { while (*s) { line[lp++] = *s++; if (lp > 4000) flush(); } }
static void pu(u64 v) { char t[24]; int i = 0; do { t[i++] = '0' + (char)(v % 10); v /= 10; } while (v);
  while (i) line[lp++] = t[--i]; if (lp > 4000) flush(); }
static void nl(void) { line[lp++] = '\n'; if (lp > 3000) flush(); }
static inline u64 rdcycle(void) { u64 v; asm volatile("rdcycle %0" : "=r"(v)); return v; }
static inline u64 rdinstret(void) { u64 v; asm volatile("rdinstret %0" : "=r"(v)); return v; }
void *memcpy(void *d, const void *s, unsigned long n) { char *a = d; const char *b = s; while (n--) *a++ = *b++; return d; }
void *memset(void *d, int c, unsigned long n) { char *a = d; while (n--) *a++ = (char)c; return d; }

#define CSRR(r) ({ u64 _v; asm volatile("csrr %0, " #r : "=r"(_v)); _v; })
#define CSRW(r, v) asm volatile("csrw " #r ", %0" :: "r"((u64)(v)))
static const u64 hev[6] = {1 | 1 << 9, 1 | 1 << 10, 2 | 1 << 12, 1 | 1 << 11, 2 | 1 << 8, 2 | 1 << 9};
static inline void hrd(u64 *v) { v[0] = CSRR(mhpmcounter3); v[1] = CSRR(mhpmcounter4); v[2] = CSRR(mhpmcounter5);
  v[3] = CSRR(mhpmcounter6); v[4] = CSRR(mhpmcounter7); v[5] = CSRR(mhpmcounter8); }
static int pout[81];
int main(void) {
  ps("LK-BEGIN nls="); pu(NLS); ps(" nwarm="); pu(NWARM); nl();
  CSRW(mhpmevent3, hev[0]); CSRW(mhpmevent4, hev[1]); CSRW(mhpmevent5, hev[2]);
  CSRW(mhpmevent6, hev[3]); CSRW(mhpmevent7, hev[4]); CSRW(mhpmevent8, hev[5]); CSRW(mcountinhibit, 0);
  CSRW(mhpmcounter3, 0); CSRW(mhpmcounter4, 0); CSRW(mhpmcounter5, 0);
  CSRW(mhpmcounter6, 0); CSRW(mhpmcounter7, 0); CSRW(mhpmcounter8, 0);
  u64 tc = 0, ti = 0, th[6] = {0};
  for (int pass = 0; pass < 2; pass++) {
    int k0 = pass ? NWARM : 0, n = pass ? NLS : NWARM;
    if (pass && NWARM == 0) k0 = 0;
    for (int k = k0; k < n; k++) {
      int cmp, bck;
      u64 h0[6], h1[6]; hrd(h0);
      u64 c0 = rdcycle(), i0 = rdinstret();
      run_logic(LS[k], &LS[k][81], pout, &cmp, &bck);
      u64 i1 = rdinstret(), c1 = rdcycle();
      hrd(h1);
      u64 ck = 0; for (int i = 0; i < 81; i++) ck = ck * 31 + (u64)(pout[i] & 15);
      if (pass == 1) { tc += c1 - c0; ti += i1 - i0; for (int e = 0; e < 6; e++) th[e] += h1[e] - h0[e]; }
      ps("LS pass="); pu(pass); ps(" k="); pu(k); ps(" cyc="); pu(c1 - c0); ps(" ins="); pu(i1 - i0);
      ps(" cmp="); pu((u64)cmp); ps(" bck="); pu((u64)(unsigned)bck); ps(" ck="); pu(ck);
      ps(" hpm="); for (int e = 0; e < 6; e++) { pu(h1[e] - h0[e]); ps(e < 5 ? "," : ""); } nl();
    }
  }
  ps("LK-END cycles="); pu(tc); ps(" insns="); pu(ti);
  ps(" hpm="); for (int e = 0; e < 6; e++) { pu(th[e]); ps(e < 5 ? "," : ""); } nl();
  flush();
  return 0;
}
