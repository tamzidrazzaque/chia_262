# Review of CHIA's follow-up direct-strided-store proposal

CHIA used the corrected cost trace and moved from an exact-tie claim to a
default-off rule that would admit a store loop when the request record equals
the scalar body cost times VF and the only excess is one length/control
`scalar_stmt`. The proposal is recorded in
[`saturn-proposal-20261206t032516z-30aa229a.json`](saturn-structural-proposals/saturn-proposal-20261206t032516z-30aa229a.json).

This is a substantive revision of the hypothesis, but it is not yet a justified
cost model. The GCC fully-with-length path charges a recurring operation when
the vector loop must advance its active length. The source says the decrementing
IV path needs one `SELECT_VL`/`MIN`; the emitted request-zero loop contains
`vsetvli`, the strided store, remaining-length subtraction, address scaling and
update, and a loop branch. The scalar loop's cost record is only one store per
element; GCC's scalar iteration cost does not include its scalar IV update and
branch. Therefore the extra vector `scalar_stmt` is not shown to be shared
scalar/vector memory work, and waiving it would hide an actual vector-loop
control charge while leaving scalar-loop control unmodeled.

The previous local tie prototype also recorded only a boolean that some
native direct-strided store occurred. It did not establish that the complete
cost-record pattern matched the proposal's “sole excess statement” condition.
The exact tie prototype had no code-generation effect on s2102 and remains
unvalidated on negative controls.

**Decision:** defer implementation and hardware evaluation of the one-unit
credit. Do not change the global request coefficient based on this one loop.
The next useful model question is whether GCC should represent scalar loop
control and vector active-length control as separate candidate costs, then
compare their relative dynamic counts. A discriminating experiment should
inspect the scalar and vector loop bodies at multiple trip counts and validate
any proposed cost change on direct-strided stores plus direct-strided loads,
contiguous stores, and indexed-memory controls. Hardware measurements are
still required before assigning GCC units from this instruction accounting.

The proposal is a genuine CHIA follow-up: its hypothesis changed after seeing
the corrected trace. It is not accepted as a model improvement because it
does not yet account for the asymmetric control costs or provide target timing.
The attached N=24 samples do not admit matched timing rows, and QEMU remains a
correctness tool only. No hardware task was dispatched for this work.
