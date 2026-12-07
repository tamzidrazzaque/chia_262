# Cost provenance and scope of a program-aware BOOM experiment

The original sweep was bounded heuristic search. Its starting table was the
pinned GCC13.2 Rocket table, not a calibrated table of BOOM instruction cycles.
The current experiment still edits the same eight scalar cost fields while
keeping each architecture's pooled scheduler and generic policies fixed.

| Setting | Origin and interpretation |
| --- | --- |
| Original integer divide `[6,6]` | Copied from `rocket_tune_info`: `COSTS_N_INSNS(6)` for both modes. Relative compiler operation costs, not six-cycle hardware latency. |
| The pair ordering | SImode/32-bit and DImode/64-bit; signed/unsigned division and remainders use the corresponding mode entry. It is not a signed/unsigned pair. |
| Original multiply `[4,4]`, FP add/multiply `[4,5]`, FP divide `[20,20]`, branch3, memory5, transfer8 | Inherited GCC defaults. Their presence in a BOOM seed does not establish BOOM calibration. |
| BOOM seed multiply3 and FP add/multiply4 | Source-informed starting guesses. Widths/resource counts are configuration facts; mapping source latencies into heuristic costs is an experimental choice. A kernel ablation later restored multiply cost4 while retaining the separate three-cycle scheduling assumption. |
| Lower divide3 probe | A deliberately different heuristic threshold in the November2 Exchange2 refinement, intended to test retaining divides versus expansion sequences. The divide-only trial produced identical application executable bytes and was skipped; it did not establish a benefit or calibrated latency. |
| Later MegaBOOM divide `[24,6]` | A workload-feedback choice: the 64-bit field was restored to its original value while retaining the higher 32-bit threshold. It is not a claim that a 64-bit divider is physically faster than a 32-bit divider. |

The concrete MegaBOOM November17 comparison held other scalar fields at their
original values. Divide `[24,40]` gave GCC270.20s, Leela284.09s, Exchange2 82.14s
on train inputs. Restoring only the 64-bit entry to6 gave269.37/284.09/82.14s.
That motivated retaining `[24,6]`; a subsequent branch3→4 trial became the selected
profile. The separate scheduling description retained assumed divide latencies
34/66. These are separate mechanisms and the scheduling assumptions were not
calibrated by the scalar sweep. Early proposal explanations were hypotheses;
runtime improvements alone do not verify their claimed code-generation cause.

Primary source:
[pinned GCC backend, original table](https://github.com/gcc-mirror/gcc/blob/c891d8dc23e1a46ad9f3e757d09e57b500d40044/gcc/config/riscv/riscv.cc#L315),
[GCC relative-cost documentation](https://gcc.gnu.org/onlinedocs/gccint/Costs.html).
Local provenance is in `chia/chipyard/cost_model.py`, `boom_model.py`, the
November17 MegaBOOM candidate001/002/003 records, and the November2 fast-root
round004 candidate001 record. There is no evidence here explaining GCC's
original authors' hardware rationale for choosing6; that would require a separate
upstream history investigation.

The program-plus-microarchitecture idea overlaps with existing work in two ways.
The current `architecture_loop.prompt` already supplies registered architecture
facts, benchmark names and same-target measured training feedback. Earlier
Exchange2 `AdaptiveProposals.feedback_proposal` also supplied `analysis_evidence`:
static application stack accesses, IRA pressure estimates, and instrumented-QEMU
train function counts. Thus, merely adding a program summary to an LLM prompt is
not a new experiment. Separately, `assembly_features.extract` already counts
per-function static opcodes. The existing `tuning_search` surrogate uses cost
settings/issue-rate features on one target; it is not a joint program/core model.
Generic microkernel ranking previously failed SPEC transfer validation.

A distinct implementation would produce a pinned `program_evidence.json` for
the training mix and combine it with the existing `architecture.json`. Program
evidence would contain mode-specific divide/remainder and multiply counts,
constant-versus-variable divisors from compiler IR, branch/loop structure, code
footprint, and estimated pressure. Optional instrumented train function/block
counts could weight static features. Such counts are functional frequencies,
not cycle costs; static stack operations are not automatically spills, and IRA
estimates are not physical register occupancy. Actual benchmark source/dumps and
licensed data remain private. Diagnostic/instrumented executions never become
performance labels for the scored, uninstrumented binaries.

The smallest useful change is an optional, versioned program-evidence field in
the existing proposal prompt. Keep the bounded scalar JSON output, compiler
builder, correctness gates, exact-ELF deduplication and FPGA measurement/cache
machinery. Do not change historical prompts: saved contexts are immutable.
The deployment output remains one shared cost table per BOOM, chosen on a fixed
training mix and applied across the full evaluation suite. Per-program tables
would be a separate, explicitly labeled specialization experiment.

The distinguishing experiment is a matched comparison of the existing
architecture-plus-feedback input against the same input with structured program
evidence. Use the same model, compiler knobs, training split, scoring rule and
candidate/evaluation budget. Reuse compatible existing controls and baseline
measurements, recording reuse as reuse. Count independent repeat keys honestly.
Track both attempted proposals and distinct executed binaries; a duplicate ELF
does not create another independent observation. Reserve additional programs
and a core for transfer tests before looking at their performance labels. With
only these two related BOOMs, a held-out-core test is a limited pilot.

If a learned ranker is later justified by sufficient data, its input should be
`(program features, core features, proposed costs)` and its target normalized
runtime/log-speedup for that same program/core. This requires a new versioned
multi-target dataset contract; the existing single-target validation guard must
remain intact. Building such a ranker is not implemented by the current loops.

Before launching this as a new research arm, agree with the collaborator on the
program representation, output granularity (one table per core versus per
program), the evidence/history each arm receives, held-out programs/cores, and
which existing measurements serve as controls. If their experiment already
uses the same joint inputs, output and splits, that would be overlap. The
appropriate next step is a shared ablation/data collection plan.

Current status on the new X264/DeepSjeng/Leela training mix: best screens are
Mega1.061645x and Large1.075984x, unconfirmed. Prior tables already achieved
1.053592x and1.075529x on this mix; new best versus prior control is0.764% and
0.042% incremental speedup respectively. These numbers do not replace the old
three-workload reference results or establish an8% full-SPEC gain. Both completed
jobs whose head-side saves failed were recovered with exact submission/checkpoint
identity and fresh native comparisons; no extra FPGA executions were created.
