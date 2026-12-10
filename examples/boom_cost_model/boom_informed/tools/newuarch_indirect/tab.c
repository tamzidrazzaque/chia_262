typedef unsigned long long u64; typedef unsigned char u8;
typedef struct { const char *name; u64 (*fn)(u64, void *); u64 iters; void *ctx; } ent_t;
u64 sw8(u64, void *), sw16(u64, void *), pk8(u64, void *), pk16(u64, void *);
#define L 8192
#define NP 6
static u8 D8[NP][L] __attribute__((aligned(64))), D16[NP][L] __attribute__((aligned(64)));
static u64 rs = 88172645463325252ULL;
static u64 rnd(void) { rs ^= rs << 13; rs ^= rs >> 7; rs ^= rs << 17; return rs; }
static const char *PN[NP] = {"const", "hot90", "hot70", "unif", "cyc", "per16"};
#define E(F, DD, P) {#F "_" #DD "_" "p" #P, F, L, DD[P]}
const ent_t KTAB[] = {
 E(sw8,D8,0),E(sw8,D8,1),E(sw8,D8,2),E(sw8,D8,3),E(sw8,D8,4),E(sw8,D8,5),
 E(pk8,D8,0),E(pk8,D8,1),E(pk8,D8,2),E(pk8,D8,3),E(pk8,D8,4),E(pk8,D8,5),
 E(sw16,D16,0),E(sw16,D16,1),E(sw16,D16,2),E(sw16,D16,3),E(sw16,D16,4),E(sw16,D16,5),
 E(pk16,D16,0),E(pk16,D16,1),E(pk16,D16,2),E(pk16,D16,3),E(pk16,D16,4),E(pk16,D16,5),
};
const unsigned KN = sizeof(KTAB) / sizeof(KTAB[0]);
static void fill(u8 (*D)[L], int N) {
  u8 per[16]; for (int j = 0; j < 16; j++) per[j] = rnd() % N;
  for (int i = 0; i < L; i++) {
    D[0][i] = 0;
    D[1][i] = (rnd() % 100 < 90) ? 0 : 1 + rnd() % (N - 1);
    D[2][i] = (rnd() % 100 < 70) ? 0 : 1 + rnd() % (N - 1);
    D[3][i] = rnd() % N;
    D[4][i] = i % N;
    D[5][i] = per[i % 16];
  }
}
void kinit(void) { fill(D8, 8); fill(D16, 16); }
