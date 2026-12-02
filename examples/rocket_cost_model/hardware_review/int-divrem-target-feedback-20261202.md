# DIV/REM cost-model target feedback — 2026-12-02

## Run identity and validity

One fresh generic-C FireSim boot ran the five exact, QEMU-validated DIV/REM
profiles from the fixed bundle. The accepted Saturn VLEN256/DLEN128 image and
driver were used on worker 2. All five ELFs passed the pre/post correctness
oracle; each produced all 40 expected rows (8 kernels × 5 trials), status 0,
and the guest shut down cleanly. FireSim reported `*** PASSED ***`; postflight
found the worker idle. The whole-boot count (4,520,745,077) is context only.

Raw `rdcycle` is the primary measurement. Counter semantics have not been
independently certified, so these are preliminary same-boot target observations,
not a confirmed performance claim. One boot does not measure between-boot
variation. Control-subtracted values are diagnostic only. In particular, the
element=2 ELF's median empty-control count was 4,628 cycles per 512 calls,
versus about 2,583 for most other ELFs. We therefore do not use adjusted cycles
to rank variants. Full five-trial raw/control rows and exact ELF identities are
in [`target-divrem-sample-001-20261202.json`](characterization/int-divrem-v1/target-divrem-sample-001-20261202.json).
Private UART, manager logs, guest result tree, and validation receipts remain
outside Git.

## Median raw target cycles

Each table value is median cycles per kernel invocation, computed from five
samples of 512 calls. This normalization is descriptive; it does not remove
boot-to-boot uncertainty.

| Kernel | Scalar control | Parent issue=1/element=0 | Issue=4/element=0 | Issue=1/element=2 | Issue=1/element=3 |
|---|---:|---:|---:|---:|---:|
| u32 div, one op/element | 162.05 | 536.13 | 536.15 | 536.15 | 536.13 |
| u32 rem, one op/element | 162.05 | 536.09 | 536.12 | 536.12 | 536.12 |
| u64 div, one op/element | 290.05 | 536.14 | 536.18 | 542.14 | 290.10 |
| u64 rem, one op/element | 290.05 | 536.18 | 536.15 | 542.12 | 290.06 |
| u32 div, two independent ops/element | 471.02 | 1,072.14 | 1,072.15 | 1,072.13 | 1,075.11 |
| u64 div, two independent ops/element | 543.04 | 1,082.20 | 1,082.21 | 1,078.14 | 543.09 |
| u32 div chain, two dependent ops/element | 281.07 | 1,072.10 | 1,072.13 | 1,072.12 | 281.16 |
| u64 div chain, two dependent ops/element | 334.06 | 1,072.15 | 1,078.10 | 1,078.12 | 334.06 |

The order=4 issue profile is effectively unchanged from parent in these kernels:
the selected loop instructions remain the same and the medians differ by at
most 0.56%. This is not evidence for increasing issue cost. Element=2 changes
some e64 lowering (including a fixed/unrolled versus runtime-VL loop choice),
but does not improve these medians; the largest listed change is about +1.1%.
Its unusual control count makes subtraction especially uninformative.

Element=3 changes the decision in a workload- and width-dependent way. For
`u64_div_single`, `u64_rem_single`, `u64_div_pair_independent`, and both chains,
as well as `u32_div_chain`, GCC selects scalar divide instructions. Their raw
medians then closely match the scalar-control ELF. For example, the u64 single
DIV/REM medians fall about 45.9% and the two dependent chains fall about
68.8–73.8% relative to parent. These are kernel-level observations for this
N=8 input, not application-level gains. Element=3 retains vector DIV for the
u32 single and independent-pair kernels, where this run shows no improvement.

## Assembly and compiler interpretation

Parent and issue=4 use `vsetivli` with e32,m1 VL=4 for the N=8 u32 single
kernel and emit vector `vdivu.vv`; the e64 single kernel uses e64,m1 VL=2 and
four vector DIV instructions to cover eight elements. Parent's two-DIV chains
emit two dependent vector DIVs per vector chunk.

Element=3 scalarizes the listed u64 kernels to `divu`; the u32 chain uses
`divuw`. It leaves vector instructions in u32 single and pair kernels. Thus the
large timing differences align with a real vector-to-scalar code change, not
merely a change in the cost dump. The distinct element=2 u64 loop shape did
not yield a measured gain here. Exact disassembly should be regenerated from
the manifest ELFs if this result is used in a later model review; no cost unit
is inferred from a hardware cycle.

## Feedback into the next CHIA iteration

The first evidence-grounded update is that the vector-side estimated-element
charge can move GCC toward a faster scalar implementation for several e32/e64
DIV kernels, while a single fixed issue increment does not move these
decisions. The scalar fallback was already priced by GCC's generic scalar
statement costs; no scalar-cost hook was changed. This supports exploring
opcode-specific vector service demand and scalar/vector break-even sensitivity,
not selecting element=3 as a final coefficient.

Next proposal: use the already measured dependent/independent DIV data, these
same-boot five-trial results, GCC cost records, and the paired disassembly to
propose a bounded e32/e64 sensitivity screen that explicitly predicts which
kernels should switch to scalar. Keep N=8 as calibration and hold out larger
trip counts and at least one pair/chain form. Reject a proposal if it merely
increases vectorization or if it cannot predict the observed scalar/vector
decision. Rebuild only candidates with distinct ELFs; evaluate the most
informative candidate on target after the VLS/VLA and memory/reduction pilots.
The model and coefficients remain provisional until repeated target feedback
and held-out generalization are available.

## CHIA follow-up and independent interpretation

A hash-bound proposal generated from the target sample, selected GCC cost traces,
exact-ELF codegen summary, and prior direct-assembly characterization is saved as
[`chia-followup-proposal-20261202.json`](characterization/int-divrem-v1/chia-followup-proposal-20261202.json).
It is explicitly **measurement-only**: validate cycle-counter semantics and
independently repeat the existing profile comparison before proposing a
coefficient change. It predicts no code or cost-record changes. This is a
reasonable next action because the target ordering is interesting but rests on
one boot, and the direct-assembly suite also has one sample per case.

The proposal should not be treated as a cost-model improvement or a complete
autonomous CHIA iteration. It is a proposal-only invocation through the existing
CHIA evidence/proposal schema with a direct Codex CLI callback; it did not run as
a Ray-backed `ChiaFunction`, implement a patch, build a compiler, or execute a
new hardware task. The next genuine optimization iteration should use the
replication and compiler decision data to propose a falsifiable structural or
numerical change, then build, correctness-check, measure, and feed that outcome
back into CHIA.

Independent compiler review found that the observed element=3 boundaries agree
with the actual GCC cost gate and disassembly: changed kernels cross from RVV
DIV/REM to scalar DIV/REM, while u32 single and independent-pair cases remain
vectorized. This supports the causal codegen explanation for this N=8 sample,
but not a general rule. The next sharper test is element=4 on the N=8 e32
single-DIV boundary, plus parent and scalar controls and a larger held-out
trip count. Retain raw target cycles as primary; do not rank by adjusted values
or convert cycles into GCC cost units.
