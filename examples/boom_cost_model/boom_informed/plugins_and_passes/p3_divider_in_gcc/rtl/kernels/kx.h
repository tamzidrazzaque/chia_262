/* adversarial kernels for the profile-free quotient-0 guard (written from scratch) */
#include "rk.h"
#define KX_N 256
extern u32 kxA_none[KX_N], kxD_none[KX_N];   /* a >= d, k ~ 2-4: fast regime, q0 = 0 */
extern u32 kxA_eq[KX_N], kxD_eq[KX_N];       /* msb(a) == msb(d), a < d in 50% (random): q0 exec is FAST (7 cyc) */
extern u32 kxA_sm[KX_N], kxD_sm[KX_N];       /* 3% q0 random (slow a<d), rest k ~ 3 */
