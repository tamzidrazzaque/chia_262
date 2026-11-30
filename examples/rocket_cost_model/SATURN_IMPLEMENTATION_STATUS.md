# Saturn structural cost-model implementation status

Updated November 30, 2026. This records implementation and private validation
status for [SATURN_COST_MODEL_PLAN.md](SATURN_COST_MODEL_PLAN.md). Licensed SPEC
inputs, source-derived dumps, binaries, assembly, and raw run logs remain private.

## Implemented

- Added an opt-in GCC vectorizer diagnostic mode that retains detailed cost
  dumps without changing ordinary role flags.
- Added a cost-dump summarizer and ELF/code-layout comparison tool. The ELF
  comparison retains instruction, relocation, and layout changes rather than
  normalizing them away.
- Added versioned structural-patch admission with exact patch review/hash
  binding, GCC source revision, before/after file hashes, backend or generic
  vectorizer allowlists, and a fixed Saturn tune identity.
- Added an isolated structural-build path. Each build gets its own pristine
  pinned GCC tree and attempt workspace; it cannot apply patches to the no-op
  source or a different candidate tree. Failed attempts remain available for
  diagnosis and are not reused as source for another attempt.
- Bound role 3 structural candidates to `-mtune=saturn-refv256d128`; roles 1
  and 2 continue to use the frozen Rocket tune.
- Added no-op build provenance for the target compiler tools, sysroot, and
  resolved runtime files.

## Phase 0 and workload evidence

The pinned GCC 15.1 source was rebuilt through the isolated `all-gcc` path. The
refreshed no-op snapshot is content-addressed as
`c6b3c935274a369f649a4ba76d565c4006a6e9ff12a8835416eab5610d63628e`; its
manifest binds the source/archive, build environment, ten target tools, eleven
resolved runtime files, wrappers, and frontend hashes. The six frontends match
the earlier no-op snapshot byte for byte.

The frozen installed GCC frontend and the fresh no-op rebuild were **not**
equivalent: the MCF executable differed in 542 function records and executable
section layout. That comparison is a confound, not evidence for a cost-model
effect. A new matched rebuilt-stock epoch was established: rebuilding MCF role
2 and role 3 with the same no-op compiler produced identical ELFs, and both
passed SPEC test validation under QEMU. This establishes a local correctness
control; QEMU time is not performance evidence.

The MCF role-2 ELF contained 23 static RVV instructions and no indexed vector
memory operations. NAB role 2 contained 757 static RVV instructions and four
static indexed loads, with no indexed stores. These counts show code-generation
reachability only; they do not establish dynamic frequency or runtime
importance. The workload cost traces and exact assembly remain private. No
mechanism has been selected from static counts alone.

## Current gate

Focused Python checks passed: 33 tests covering the touched compiler builder,
patch admission, diagnostics, ELF comparison, and SPEC role configuration.
`py_compile` and `git diff --check` also passed. A repository-wide test run
previously exposed environment/repository issues (pytest is unavailable in the
available Python environments and an existing proposer test expects a
different model name); those are not changed here.

No structural GCC patch has been authored, reviewed, or built. No new candidate
has been compiled, no F2 task was run, and no performance claim is made. The
next plan step is to trace one workload region from GCC cost record to emitted
code and establish runtime importance where possible; then choose and review
one falsifiable mechanism before building its candidate.
