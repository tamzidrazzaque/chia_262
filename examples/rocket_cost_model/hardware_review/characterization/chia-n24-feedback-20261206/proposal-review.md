# CHIA proposal review: direct-strided-store equality policy

CHIA's proposal `saturn-proposal-20261206t024432z-11fcf23f` is a substantive follow-up. It rejected the common-demand cancellation as ineffective and proposed a narrow tie-policy experiment. The proposal is **not approved for a hardware claim or default promotion**.

At GCC revision `1b306039ac49f8ad91ca71d3de3150a3c9fa792a`, `tree-vect-loop.cc:5109-5124` computes:

```text
saving_per_viter = scalar_single_iter_cost * assumed_vf - vec_inside_cost
```

For s2102, the recorded parent terms are `1 * 8 - 8 = 0`. Adding an identical eight-unit common memory-demand term to each side still cancels. CHIA's proposed next step is different: test whether an explicitly identified exact tie for a native direct-strided store should select vector code.

There are two limits. First, GCC currently treats `saving_per_viter <= 0` as non-profitable and exits before deriving a finite minimum-trip threshold. A tie experiment cannot be implemented safely by changing `<=` to `<`; it needs an explicit target policy or a separately recorded model adjustment. Second, current target evidence does not show a vector advantage at this tie. The two N=24 boots passed correctness but admitted no matched parent/request2 rows. Earlier s2102 store-request0 runs include successful worker1 samples and a worker2 full-array failure. Those readings remain exploratory and do not validate a tie credit.

The target cost consumer can recognize `vector_strided_request_store` in `costs::add_stmt_cost`; `costs::finish_cost` runs before generic profitability reads the completed body cost. A local, default-off prototype is technically feasible, but a one-unit credit would be an experimental policy, not a hardware-derived coefficient. It must be exact-store scoped, leave loads/indexed/contiguous paths unchanged, preserve parent traces when disabled, and include a second direct-strided-store shape as a local control.

The next admissible step is a local-only prototype plus cost trace, assembly, and correctness screen. Hardware remains gated on a usable scale/completion protocol and a fresh exact parent/candidate comparison. The machine-readable review contains the source, test, and claim gates: [`proposal-review.json`](proposal-review.json).
