/* bdp_rt.c: runtime for the bdprof GCC plugin.
   Aggregates per-site division operand statistics and the MegaBOOM (rocket
   MulDiv, divUnroll=1, early-out) issue-to-dependent latency model
       lat = L_unit + 3,  L_unit = 1 + neg_in + N + neg_out
       N = 65                    if d == 0 or eOutPos == 0
         = 66 - eOutPos          eOutPos = 63 - ((msb(a) - msb(d)) mod 64)
   (rtl-model/boomhw/muldiv_model.py closed_form_cycles; RTL-validated).
   Output: $BDP_OUT/bdp.<pid>.txt (default BDP_DEFAULT_DIR), written at exit.
   Single-threaded use only.  */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <errno.h>
extern char *program_invocation_short_name;

#ifndef BDP_DEFAULT_DIR
#define BDP_DEFAULT_DIR "/tmp"
#endif
#define NTOP 8
#define HBITS 16
#define HSIZE (1u << HBITS)

typedef struct {
  const char *site;
  unsigned flags;
  uint64_t n, lat, q0, q1, lat_q0, lat_q1, msblt, neg, d0, pow2, same_d;
  uint64_t last_d;
  uint64_t khist[66]; /* 0: msb(a) < msb(d); 1+k: k = msb(a)-msb(d) >= 0 */
  uint64_t topv[NTOP], topc[NTOP];
} site_t;

static site_t *tab;
static int registered;

static inline int msb64(uint64_t x) { return x ? 63 - __builtin_clzll(x) : 0; }

/* Returns core latency; fills magnitudes.  */
static unsigned lat_model(int sgn, int mod, int w32, uint64_t a, uint64_t d,
                          uint64_t *ma, uint64_t *md, int *an, int *dn) {
  unsigned bits = w32 ? 32 : 64;
  uint64_t mask = w32 ? 0xffffffffull : ~0ull;
  a &= mask; d &= mask;
  *an = sgn && ((a >> (bits - 1)) & 1);
  *dn = sgn && ((d >> (bits - 1)) & 1);
  if (*an) a = (-a) & mask;
  if (*dn) d = (-d) & mask;
  if (w32 && *an && a == 0) a = 1ull << 31;
  if (w32 && *dn && d == 0) d = 1ull << 31;
  *ma = a; *md = d;
  unsigned neg_in = (*an || *dn) ? 1 : 0, n, neg_out;
  if (d == 0) {
    n = 65;
    neg_out = (mod && *an) ? 1 : 0;
  } else {
    int dm = msb64(a), vm = msb64(d);
    int e = 63 - (((dm - vm) % 64 + 64) % 64);
    n = e < 1 ? 65 : 66 - e;
    neg_out = mod ? (unsigned)*an : (unsigned)(*an != *dn);
  }
  return 1 + neg_in + n + neg_out + 3;
}

static void dump(void) {
  if (!tab) return;
  const char *dir = getenv("BDP_OUT");
  if (!dir) dir = BDP_DEFAULT_DIR;
  char path[4096];
  snprintf(path, sizeof path, "%s/bdp.%s.%d.txt", dir, program_invocation_short_name, (int)getpid());
  FILE *f = fopen(path, "w");
  if (!f) return;
  for (unsigned i = 0; i < HSIZE; i++) {
    site_t *s = &tab[i];
    if (!s->site) continue;
    fprintf(f, "%s\t%u\t%llu\t%llu\t%llu\t%llu\t%llu\t%llu\t%llu\t%llu\t%llu\t%llu\t%llu\t", s->site,
            s->flags, (unsigned long long)s->n, (unsigned long long)s->lat,
            (unsigned long long)s->q0, (unsigned long long)s->q1, (unsigned long long)s->lat_q0,
            (unsigned long long)s->lat_q1, (unsigned long long)s->msblt,
            (unsigned long long)s->neg, (unsigned long long)s->d0, (unsigned long long)s->pow2,
            (unsigned long long)s->same_d);
    int first = 1;
    for (int j = 0; j < NTOP; j++)
      if (s->topc[j]) {
        fprintf(f, "%s%lld:%llu", first ? "" : ",", (long long)s->topv[j],
                (unsigned long long)s->topc[j]);
        first = 0;
      }
    if (first) fputc('-', f);
    fputc('\t', f);
    first = 1;
    for (int j = 0; j < 66; j++)
      if (s->khist[j]) {
        fprintf(f, "%s%d:%llu", first ? "" : ",", j - 1, (unsigned long long)s->khist[j]);
        first = 0;
      }
    fputc('\n', f);
  }
  fclose(f);
}

void __bdp_rec(const char *site, uint64_t a, uint64_t d, unsigned flags) {
  if (!tab) {
    tab = (site_t *)calloc(HSIZE, sizeof(site_t));
    if (!tab) return;
  }
  if (!registered) { registered = 1; atexit(dump); }
  uintptr_t h = ((uintptr_t)site * 0x9E3779B97F4A7C15ull) >> (64 - HBITS);
  site_t *s;
  for (;;) {
    s = &tab[h & (HSIZE - 1)];
    if (s->site == site) break;
    if (!s->site) { s->site = site; s->flags = flags; break; }
    h++;
  }
  int sgn = flags & 1, mod = (flags >> 1) & 1, prec = (flags >> 8) & 0xff;
  int w32 = prec <= 32;
  uint64_t ma, md;
  int an, dn;
  unsigned L = lat_model(sgn, mod, w32, a, d, &ma, &md, &an, &dn);
  s->n++;
  s->lat += L;
  if (an || dn) s->neg++;
  if (md == 0) s->d0++;
  else {
    if (ma < md) { s->q0++; s->lat_q0 += L; }
    else if (ma - md < md) { s->q1++; s->lat_q1 += L; }
    if ((md & (md - 1)) == 0) s->pow2++;
  }
  if (md && msb64(ma) < msb64(md)) { s->msblt++; s->khist[0]++; }
  else if (md) s->khist[1 + (msb64(ma) - msb64(md))]++;
  if (s->n > 1 && d == s->last_d) s->same_d++;
  s->last_d = d;
  /* Misra-Gries top-N on the raw divisor value.  */
  int64_t dv = sgn ? (w32 ? (int64_t)(int32_t)d : (int64_t)d) : (int64_t)d;
  int j, empty = -1;
  for (j = 0; j < NTOP; j++) {
    if (s->topc[j] && s->topv[j] == (uint64_t)dv) { s->topc[j]++; break; }
    if (!s->topc[j] && empty < 0) empty = j;
  }
  if (j == NTOP) {
    if (empty >= 0) { s->topv[empty] = (uint64_t)dv; s->topc[empty] = 1; }
    else for (j = 0; j < NTOP; j++) s->topc[j]--;
  }
}
