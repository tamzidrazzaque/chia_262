# CHIA direct-strided entry=16 follow-up review

## Decision

Keep as a plausible numeric candidate for a reversed-order repeat. Do not
describe entry=16 as a newly discovered candidate or promote it globally: the
exact value has already been compiled and measured on the stride-176 family.

## What CHIA incorporated

The proposal
[`direct-strided-entry-feedback-20261205t224548z-844917d6.json`](../../proposals/chia-structural-history/direct-strided-entry-feedback-20261205t224548z-844917d6.json)
(SHA-256 `ade67d9dab96e4d8861fc20673cabcfbc65c430ef09d4b3834d7d03ba7e4e3a3`)
uses the two-boot request=2 boundary, local cost traces, and the existing
entry=16 results. It rejects recurring request=2 as a global treatment because
it scalarizes N=32 cases whose vector parent has lower raw-cycle medians, and
suggests comparing the existing one-time entry coefficient 16 against 0.
That is a substantive evidence-informed refinement, but not yet a new
implementation or experiment.

## Existing evidence and limits

The existing
[`entry16 two-worker result`](direct-strided-entry16-two-worker-results-20261204.json)
already evaluated the value on stride-176 read-modify-write cases and direct
store controls. Entry=16 selected scalar code at N=24/32/48 and had lower raw
medians than the vector parent in those three read-modify-write cases; direct
store controls were near parity. The two workers used the same fixed role
order, and the run is still exploratory because cycle semantics are not
certified. Those data support a targeted repeat, not generalization to other
strides, working sets, widths, or mixed load/store patterns.

The separate two-boot request=2 comparison reinforces why a single recurring
request coefficient is inadequate: its scalar code is faster at N=8/16 in the
recorded samples, while the vector parent is faster at N=32. The repeated
ratios are stable across boots, but the rdcycle methodology is still not
certified. No cycles have been converted to GCC cost units.

## Next discriminating experiment

If hardware timing semantics pass the outstanding audit, reuse the exact
existing entry=16 and entry=0 ELF identities in a fresh, reversed-order
stride-176 batch on an admitted worker. Include N=24/32/48 read-modify-write
cases and the existing direct-store control, full-output correctness, raw
cycles, scaling/completion controls, and the exact ELF hashes. Do not rebuild
or retune merely to repeat the candidate. Keep the nine-case request=2 family
as a separate result; do not pool unlike access shapes. If the counter gate
remains unverified, report the sample as exploratory and do not use it to
promote entry=16.

The other CHIA thread—the exact-tie rule for s2102—is independent. It should
remain deferred until a compiler-local screen proves the exact direct-store
predicate and its load/indexed/non-tie controls.
