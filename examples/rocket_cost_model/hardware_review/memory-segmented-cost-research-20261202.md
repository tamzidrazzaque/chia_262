# Segmented memory costing and alternatives to issue/request coefficients

**Scope.** Source and artifact review only, using canonical repository `9f3e114831f1559e4aa7ea542c99a610cea0932f` and its pinned GCC/Saturn/Rocket reports. No implementation, build, benchmark, or hardware dispatch was performed. The canonical checkout was not modified.

## Main conclusion

The current `indexed_setup`, `direct_strided_issue`, and `direct_strided_request` controls do not model segmented memory. They apply to native indexed/direct-strided vector IFNs; segmented AoS lane operations travel through GCC's `VMAT_LOAD_STORE_LANES` accounting and Saturn's dedicated segmenter/buffers. Raising a strided request coefficient to penalize segmented loads/stores would miss the relevant consumer. Reusing the indexed request class would conflate vector-indexed element requests with a contiguous segmented byte stream and its transpose work.

The current per-NF `segment_permute_N` fields are the reachable starting point, but they are fixed additive charges per charged field/vector record. They do not explicitly represent EEW-sensitive segmenter rate, direction, finite fill/drain, or a shared aggregate group operation. They also do not cover every final segmented instruction: aligned lane paths are recognized; unaligned costs use separate kinds and bypass the adjustment. Thus the opportunity is not simply “add another request coefficient.” It is to make the segment group visible as one cost object, with separate memory and transpose demand, and preserve the ordinary memory/base model.

## Focused challenge to the proposed H2

H2's direction is plausible, but “add a residual per actual cost record” is not yet a sufficient accounting rule. For one concrete reachable case—an **aligned, conventional non-SLP NF2 interleaved vector load**, with one vector copy and a complete `VMAT_LOAD_STORE_LANES` group—the existing middle-end visits and costs both field vectors. If `L` is the ordinary aligned vector-load cost and `p2` is the NF2 adjustment, current target accounting is:

```text
C_old = 2 * (L + p2)   # one charged record per field, one copy
```

For `c` copies it is `c * 2 * (L + p2)`. This follows from the load-lanes member/copy loop and `vect_get_load_cost`, not from counting two final assembly instructions. Any alternative must therefore say which exact pieces it replaces. A group-aggregate treatment that retains the ordinary memory baseline and replaces only the NF2 surcharge is:

```text
C_new = c * (2 * L + R_load(NF=2, EEW, VL, alignment, mask))
```

It is **not** `2 * (L + p2) + R_load`, which duplicates the current surcharge, nor `2 * L + 2 * R_load`, which counts a whole-group residual once for each field. For this aligned case, the ordinary per-field `vector_load` records are the baseline being preserved; the two `segment_permute_2` increments are the candidate to replace. The scalar comparison retains its own scalar-load records. Do not replace them with a vector group cost.

This path is reachable by GCC's aligned interleaved-load lane-group accounting and the target's NF2 `VMAT_LOAD_STORE_LANES` adjustment. The existing source audit is not a workload profile: it does not establish that a TSVC or application site reaches this exact non-SLP aligned case. Before calling it an exercised opportunity, a source-exact dump must demonstrate `group_size=2`, `count`/`ncopies`, the access-kind, alignment, loop vector mode, and the selected tuple mode; disassembly must then show that the site lowers as `vlseg2e*` rather than a permutation/scalar sequence. For a target candidate the normalized aggregate in the trace must match the above accounting. SLP loads, unaligned records, gap charges, multiple copies, and tails are explicitly outside this first path.

## Reachable residual equation, with units kept honest

For the same aligned NF2 conventional group, let `D_m` be source-derived contiguous 16-byte memory-beat demand; let `D_in` and `D_out` be the pinned Saturn segment-input and field-row output handshake demands for the group and direction. These are **counts in different hardware stages**, not elapsed-cycle values. Define a common-scale GCC-cost service abstraction with fitted/selected weights `w_m`, `w_in`, `w_out` and a finite group term `b_load`:

```text
S_load = max(w_m * D_m, w_in * D_in, w_out * D_out)
R_load = max(0, S_load - w_m * D_m) + b_load
C_new  = c * (2 * L + R_load)
```

The `max` is a hypothesis for overlapped steady service, not an achieved schedule; the residual subtracts the already-preserved memory-service component so the segment model does not charge the same beats twice. `b_load` represents finite fill/drain/startup only where the selected cost region can represent it. These weights are abstract GCC units. This expression does **not** equate handshake counts, cycles, or GCC units, and it does not assert that a GCC hook presently has enough loop-phase information to charge `b_load` correctly. If only body-cost records are reachable, initially omit a one-time term and record that limitation rather than spreading it over every vector copy.

For illustration, aligned NF2/e32/VL8 has 64 payload bytes and `D_m=4`; the existing RTL analysis gives `D_in=8`, `D_out=4` for its full-tile example. These values make the candidate residual structurally nonzero only under service weights that make the input stage dominant. The counts alone do not determine the residual's numeric value or even its calibrated cost. For e64/VL4, the corresponding source-derived counts are 4 memory beats and 4 segment inputs, so the hypothesis predicts a different steady residual; finite fill/drain can still distinguish the short case. This is a compiler-model falsifier, not evidence that one code shape is faster.

## Source-grounded compiler reachability

The pinned source audit in `SATURN_VECTOR_MEMORY_COST_AUDIT.md` and `hardware_review/parameters/segment_permute_2.md` records:

- `riscv_vector::costs::segment_loadstore_group_size` applies the NF-specific segment adjustment only to data references recorded as `vector_load` or `vector_store`, whose group head is `VMAT_LOAD_STORE_LANES`.
- The adjustment is added to the ordinary vector memory cost in `add_stmt_cost`; GCC then records `count × adjusted_stmt_cost` in the body/prologue/epilogue region. The default `segment_permute_N=1` is per charged field/vector record, not per emitted `vlsegN` instruction, request, or element.
- For a conventional complete non-SLP group of NF fields and one copy, the current accounting is NF × (ordinary base + pNF). The store path explicitly counts group size per copy. The load path visits members and accounts separately for unused-result gaps. SLP changes `ncopies` and its group accounting; the conventional NF multiplier must not be assumed for every SLP pattern.
- Unaligned-supported accesses recorded as `unaligned_load` / `unaligned_store` bypass this segment adjustment even if final lowering emits a segmented instruction. Explicit RVV tuple intrinsics and permutation-based interleavings also do not automatically reach this parameter. Tuple/optab legality is selected before profitability; an estimate must not make an illegal NF/LMUL/EMUL tuple appear viable.
- The cost-table VLS/VLA selector is based on the loop vector mode. A VLS initializer's existence is not proof that the specific tuple mode is reachable for that VLS case.

By contrast, the existing indexed/direct-strided memory route records `cnunits` scalar load/store surrogates for native gather/strided IFNs and maps them through its own target path. The Saturn memory model already separates one-time direct-strided issue from estimated-lane request cost. These are different GCC paths. Applying them again to a segmented record would double-charge memory already represented by the lane-load/store records.

## Saturn mechanism and relevant evidence

The source-derived audit for the accepted REF VLEN256/DLEN128 configuration describes a dedicated segment transpose path between memory and vector registers, using double-buffered segment buffers. The TileLink memory interface is 16 bytes wide. The two resources can overlap, but the buffer does not erase the segmenter's element/field progression. For NF2, one accepted segment element carries `2 × EEW` useful bytes into the transpose path. The source audit's steady input-rate fraction relative to a 16-byte beat is therefore min(1, 2×EEW_bytes/16): 1/8, 1/4, 1/2, 1 for EEW8/16/32/64. Load field-row drain and store field-chunk/segment-row handshakes add direction-specific work. Startup, tail, response ordering, and backpressure remain outside these asymptotic rates.

For an aligned unit `vlseg2e32` example at VL8, 64 payload bytes need at least four 16-byte address requests, while the transpose path needs eight segment-input handshakes and four field-row outputs; the overlap can hide some drain work, but not the input rate. At NF2/EEW64/VL4, the same 64 bytes take four 16-byte requests and four segment-input handshakes; the steady transpose bottleneck is much smaller, although finite fill/drain remains. These counts are source-derived stage-demand bounds, **not** measured cycle counts, complete instruction latency, DRAM transactions, or GCC cost units.

The existing target memory suite did not characterize segmented instructions. Its completed hot-memory tests cover contiguous, strided, and indexed e64,m1 operations only. The `memory-v1` records explicitly exclude segmented memory. There are no segmented Saturn target-cycle measurements in the reviewed packet. Do not claim the stage-bound ratio predicts application speed or a coefficient value.

## Alternative structural formulation

Treat a segmented operation as an aggregate group, not as NF unrelated scalar-lane requests. Let:

```text
payload_bytes = NF * VL * EEW_bytes
Dmem          = aligned 16-byte request demand for that payload
Dseg_in       = segmenter input handshakes for this group and direction
Dseg_out      = segment-buffer / VRF handshakes for this group and direction
Dother        = any separately demonstrated port or sequencing demand
Dsteady       = max(Dmem, Dseg_in, Dseg_out, Dother)
```

`Dseg_in` and `Dseg_out` must be derived from the pinned RTL rules for the exact load/store, NF, EEW, VL, mask, and tail case; do not substitute `NF × estimated lanes` without checking the actual buffer handshake count. For a long steady stream, the extra segment resource demand is conceptually the **residual bottleneck** beyond the ordinary memory baseline, not a sum of memory request demand plus transpose demand:

```text
C_group = C_memory_base
        + alpha_direction,NF,EEW * max(0, Dsteady - Dmem)
        + beta_direction,NF,EEW * F_group
```

`F_group` is finite fill/drain/setup work for a short isolated group and tends to amortize in a long loop. `alpha` and `beta` are abstract common-scale GCC cost coefficients; no cycle-to-GCC conversion is proposed. A max is only a first-stage-overlap hypothesis: buffer depth, dependencies, shared FIFO order, and backpressure can make the realized schedule longer. It is still structurally better than charging all stage demand additively or treating pipeline depths as latency.

The falsifiable starting claim is directional: **for otherwise matched legal grouped accesses, the incremental segment charge per payload should be larger at narrow EEW, and finite setup/drain should matter more at short VL; NF/EEW/direction can change the boundary.** Load and store remain separate. For generic NF, `NF×EEW` informs bytes per segment element, but actual RTL paths and row subdivision must be checked for each NF; the NF2 rate equation is not evidence that all NF values use an identical service law.

## Narrow local trace plan and double-count guards

1. Use one source-exact **aligned NF2 conventional lane-load** probe (AoS fields, no SLP requirement) and an unaligned negative control. Dump NF, EEW, loop vector mode, tuple/EMUL legality, copies, count, region, alignment kind, access kind, and final lowering. The initial trace must reproduce `c * 2 * (L+p2)` at the eligible record before a structural treatment is considered.
2. Keep a scalar control and a contiguous SoA non-segmented control. Confirm exact selected source and generated `vlseg2e*` instruction. Preserve the exact scalar/non-Saturn and unsupported-lowering fallbacks. Do not infer reachability from a VLS/VLA cost table alone.
3. In the treatment, replace only the two eligible `p2` additions for each conventional group with one aggregate `R_load`; preserve `c*2*L`. Do not return a whole-group total for each of the two field records, and do not add the residual on top of the existing `p2` terms. Keep the base memory service, segment-transpose residual, and startup/finalization accounting distinct.
4. Do not apply direct-strided issue/request coefficients, indexed setup/request coefficients, generic `vec_perm` cost, and segment residual to the same work unless the trace proves they represent distinct generated operations. Integrated memory transposition is not a generic shuffle; explicit permutations surrounding a non-segmented fallback are separate only if emitted and separately recorded.
5. Only after the first path's trace is exact, add partially aligned/un-aligned accesses, SLP tuple loads, scalar remainder/tail, masks, and legal NF×EMUL limits to the reachability matrix. Unaligned paths require a dedicated record hook or must remain explicitly out of scope; do not assume changing `segment_permute_N` reaches them.

This could be introduced as a narrow aggregate segment cost kind (count once per grouped operation), with direction/NF/EEW and region metadata retained to the target cost consumer. A temporary per-field-normalized control should preserve total neutral cost. If the existing API cannot retain group identity, add only metadata needed to identify the group at `add_stmt_cost`; avoid a broad compiler framework or a post-hoc surcharge. No implementation is proposed until a compiler trace proves this exact path changes a decision or a locally interpretable profitability boundary.

## Local falsification matrix before any hardware slot

Use one legal AoS source and hold flags/compiler revision fixed. Screen `NF=2,4` and EEW32/64 first; include narrow EEW8/16 only if the selected tuple and input are legal. Vary short and amortized VL/trip counts, aligned versus unaligned, load versus store, and conventional versus SLP. Keep one NF/EEW/trip region held out. For each case collect:

- old and candidate costs by exact record/category/region, with aggregate group totals;
- vectorizer profitability thresholds and selected mode/VF;
- assembly, actual SEW/LMUL/VL settings, spills, memory instructions, and any permutations;
- correctness over the complete field arrays and exact ELF hashes.

First falsifier: the unmodified exact trace does not show `c * 2 * (L+p2)` for the NF2 group, or final assembly does not contain the predicted segmented load. Second: at neutral weights, aggregate replacement does not preserve the original total `c * 2 * (L+p2)`. Third: changing only the segment residual changes the SoA negative control, scalar control, unsupported path, or unrelated memory records. Fourth: the predicted short-VL versus long-VL trend is absent from the compiler's profitability boundary. If assembly/ELF remains identical, no hardware dispatch is justified for this coefficient screen. If code differs and passes correctness, timing must compare matched parent/candidate code, not infer performance from vectorization counts.

## Relationship to present coefficient model

| Mechanism | Existing reachable abstraction | Gap / next distinction |
|---|---|---|
| Native indexed IFN | setup + estimated-lane request surrogate | Keep indexed setup separate from element-request service; replace scalar surrogate, do not add another full charge. |
| Supported direct-strided IFN | one issue cost + `cnunits`-scaled request term | Same operation path only; issue sensitivity may move cost without changing code. |
| Segmented AoS lanes | `segment_permute_N` added per eligible field/vector record | Add group identity and distinguish segmenter rate, ordinary memory demand, direction, EEW, and finite fill/drain; audit SLP/unaligned reach. |
| Ordinary contiguous lanes | base vector load/store costs | Retain as memory baseline; segmented transpose residual must not re-charge its request/port work. |

This formulation is a research hypothesis, not a recommendation for numerical settings. Existing segment audits already supply the hardware source analysis; the next useful result is a source-exact compiler record/codegen sensitivity study that establishes reach before commissioning a dedicated segmented target characterization.
