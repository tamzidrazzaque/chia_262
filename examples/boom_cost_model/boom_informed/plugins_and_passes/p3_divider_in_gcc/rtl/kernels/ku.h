/* UCT child-selection pattern kernel (from scratch; operand distributions follow the leela bdprof site profile:
   visits mostly < 200, wins 0 in ~15% of visited children, rave visits ~20-2000). */
#define KM_N 256
#define KM_P 4
extern unsigned km_slice;
#define POOL (KM_N * KM_P)
typedef struct { int visits, wins, rvisits, rwins; } node_t;
extern node_t kuN[POOL];
