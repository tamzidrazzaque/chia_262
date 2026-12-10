/* kd-tree neighbour search with the pattern of a molecular-dynamics pair-list code where a
   recursion-depth partition index is reduced modulo (dim+1) at every call
   (written from scratch).  */
#include "rk.h"
typedef struct kn_node { struct kn_node *lo, *hi; int n; } kn_node_t;
#define KN_N 384
#define KN_NQ 6
extern kn_node_t *kn_root;
extern double kn_x[4 * KN_N];
extern int kn_frozen[KN_N];
extern int kn_dim;            /* runtime 3 */
extern double kn_cut;
extern int kn_lo[KN_N], kn_up[KN_N];
