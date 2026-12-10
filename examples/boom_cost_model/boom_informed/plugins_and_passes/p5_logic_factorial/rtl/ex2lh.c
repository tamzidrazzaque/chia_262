/* p3-anish-ablation RTL harness for an externally compiled solver kernel (fixed compiler for all variants).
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

static int pout[81];
int main(void) {
  ps("LK-BEGIN nls="); pu(NLS); ps(" nwarm="); pu(NWARM); nl();
  u64 tc = 0, ti = 0;
  for (int pass = 0; pass < 2; pass++) {
    int k0 = pass ? NWARM : 0, n = pass ? NLS : NWARM;
    if (pass && NWARM == 0) k0 = 0;
    for (int k = k0; k < n; k++) {
      int cmp, bck;
      u64 c0 = rdcycle(), i0 = rdinstret();
      run_logic(LS[k], &LS[k][81], pout, &cmp, &bck);
      u64 i1 = rdinstret(), c1 = rdcycle();
      u64 ck = 0; for (int i = 0; i < 81; i++) ck = ck * 31 + (u64)(pout[i] & 15);
      if (pass == 1) { tc += c1 - c0; ti += i1 - i0; }
      ps("LS pass="); pu(pass); ps(" k="); pu(k); ps(" cyc="); pu(c1 - c0); ps(" ins="); pu(i1 - i0);
      ps(" cmp="); pu((u64)cmp); ps(" bck="); pu((u64)(unsigned)bck); ps(" ck="); pu(ck); nl();
    }
  }
  ps("LK-END cycles="); pu(tc); ps(" insns="); pu(ti); nl();
  flush();
  return 0;
}
