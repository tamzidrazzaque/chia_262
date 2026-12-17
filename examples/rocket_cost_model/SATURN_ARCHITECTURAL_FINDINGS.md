# Architectural findings and cost-model changes

This synthesis does not replace RTL/source audits or run receipts. Costs are abstract GCC profitability units, not cycle estimates. The exact selected profile is in the integrated campaign.

The implemented GCC consumer and parameter definitions are in the
[hash-bound i009 cumulative patch](candidates/saturn-comprehensive-v2/i009-cumulative.patch)
and its [source manifest](candidates/saturn-comprehensive-v2/i009-cumulative-patch-manifest.json).
The relevant GCC translation unit is `gcc/config/riscv/riscv-vector-costs.cc`;
the exposed parameters are defined in `gcc/params.opt`. Candidate historical
patches and source-level reachability screens are retained beside the frozen
patch and in `hardware_review/characterization/`.

## Target and width semantics

The evaluated target is Rocket scalar plus Saturn vector, VLEN 256 bits, DLEN 128 bits and a 128-bit contiguous memory request payload. VLEN is architectural vector capacity; DLEN is the physical datapath/service width used for the model's group estimate. A 256-bit operation is therefore estimated as two 128-bit service groups. The V2 hooks expose `cost_vlen_bits` and `cost_dlen_bits`; i009 fixes them at 256 and 128. This remains a proxy and does not model active VL, overlap, pipeline depth or every LMUL interaction.

## Integer scalar versus vector division

Stock cost behavior did not represent Saturn's sequential element-wise vector integer DIV/REM penalty in this cost consumer. Rocket scalar divide has early-out behavior unlike Saturn's vector lane iteration. RTL and prior timed N12 evidence showed large savings when avoiding vector divide for tested operand distributions. Historical N12 exploratory geometric mean was about 4.57x over stock across 16 related mode/kernel groups; it is architectural evidence, not the final suite result.

The model adds DIV/REM issue and estimated per-element service to vector statement cost. i009 retains `int_div_element=4`, issue cost 1. Source is `gcc/config/riscv/riscv-vector-costs.cc`, parameters in `gcc/params.opt`. Final DIV/REM family geometric mean was 2.069x versus stock. This is an integrated result and not an isolated causal estimate.

## Operation-specific floating point

V2 provides separate issue/service controls for add, subtract, multiply, FMA, divide, square root, compare and conversion. Streaming classes use `issue + ceil(estimated vector register bits / DLEN) * group_service`; divide/square root use `issue + estimated element count * element_service`. Reductions stay on GCC's separate recurrence/finalization path. Some controls did not cross compiler decision boundaries. The FMA probe contracted to `vfmadd.vv`, so separate multiply/add records did not prove an FMA parameter effect. Final FP and reduction families were neutral (~0.999x and 1.000x GMs): model expressiveness is not a demonstrated performance gain.

## Contiguous memory beats

The generic vector load/store record represents issue but not all 128-bit beat service. The model has direction-specific beat width and extra/full-beat service based on estimated payload and known misalignment. Full-beat and legacy excess-beat terms are mutually exclusive. i009 uses `contiguous_beat_bits=128`, load service=1, store service=4, and zero legacy extra-beat terms. It is scoped to ordinary contiguous accesses, not strided/indexed/segmented/reverse/unknown-layout accesses.

## Strided loads, stores and loop entry

GCC's base vector memory cost did not distinguish Saturn direct-strided request demand. The model separates load request, store request, optional issue and one-time loop entry. i009 uses entry=16, load request=2, store request=0, issue=0; scalar/vector loop-control terms are zero. These are cost units selected by compiler/target evidence, not cycle conversions. The strided family GM was 1.932x; TSVC s2102 selected a vectorized strided-store loop. Earlier scalar-induction/backedge corrections regressed some trip-count boundaries and remain disabled.

## Indexed and segmented memory

Indexed operations receive an explicit setup/address-generation term; i009 uses `indexed_setup_per_vector_op=1`. Segmented/interleaved loads have a scoped residual service term, final value 1, while uncovered paths retain parent costs. Screening showed cost-hook reach for a specific NF2 case but emitted `vlseg2e32.v` assembly stayed unchanged. This supports accounting reach, not a segmented workload speedup. Remaining limits include field-record multiplicity, direction/EEW/VL effects and sequencer overlap.

## Evidence strength

The final frozen profile combines prior successful DIV/REM and memory mechanisms. FP-class detail, indexed setup, segmented residual and contiguous beat service are supported by architectural/compiler evidence but did not improve performance in the measured cases. The final CSV and characterization records define each claim's scope.

## Formula and source map

The parent GCC/RISC-V cost tables provide generic issue, gather/scatter,
segment-permute and scalar memory costs. The i009 changes add target-aware
terms through `riscv.cc`, `riscv-vector-costs.cc`, and `params.opt`; all three
are preserved in the cumulative patch. The model is enabled only when GCC's
Saturn/native gather-scatter cost path is selected, and the numerical
coefficients are abstract GCC cost units.

| Mechanism | Baseline representation | i009 formula/condition and source hook | Evidence and measured scope |
|---|---|---|---|
| Integer vector DIV/REM | Parent Saturn vector statement has unit cost; scalar Rocket divide is separately modeled. | For `TRUNC_DIV_EXPR`/`TRUNC_MOD_EXPR` when the parent statement cost is 1: `issue + estimated_elements × element_cost`. `riscv-vector-costs.cc`; i009 issue=1, element=4. | Saturn iterative lane unit versus Rocket scalar early-out RTL analysis; N12 hardware exploratory GM ~4.57x and final DIV/REM family GM 2.069x. Neither is a universal cycle law. |
| VLEN/DLEN | Parent generic records do not distinguish Saturn vector capacity from physical execution/service groups. | Group count `ceil(estimated_vector_type_bits / DLEN)` for streaming class costs; target-cost VLEN override and DLEN parameter are in `riscv.cc`/`riscv-vector-costs.cc`. i009 VLEN=256, DLEN=128. | Target config and RTL establish widths; this proxy does not model runtime VL, overlaps or all LMUL cases. |
| Integer ALU/multiply instruction issue and service | Parent vector statement cost is the starting record and does not split issue from width-dependent group service. | For classified integer add/sub/bitwise/shift/negate or multiply when coefficients are non-neutral: replace the statement record with `issue + service × ceil(vector_bits/DLEN)`. `riscv-vector-costs.cc`; i009 leaves issue=1/service=0, preserving the parent record. | Hook is available for future calibrated profiles; i009 did not use this mechanism to claim a measured gain. |
| FP classes | Parent generic vector statement cost. | Non-reduction FP classes, when non-neutral: `issue + service × ceil(vector_bits/DLEN)` for add/sub/mul/FMA/compare/convert; `issue + service × estimated_elements` for div/sqrt. This replaces the generic statement charge. `riscv-vector-costs.cc`. | Cost-hook and compile screens support reachability. FP/reduction result families were neutral; FMA contraction limited isolated attribution. |
| Contiguous beats | Generic vector load/store record captures an instruction/issue cost, not every memory beat. | For `VMAT_CONTIGUOUS`, known nonnegative misalignment: `transfer_bits = estimated_payload_bits + 8×misalign`; `beats=ceil(transfer_bits/beat_bits)`. Add direction-specific full-beat service per beat, or legacy excess-beat service `max(0, beats−1)`; the two coefficient modes are mutually exclusive. Excludes separate residual NF2 path. `adjust_stmt_cost`. | 128-bit bus evidence; i009 load=1/store=4 full-beat units, legacy terms zero. No isolated general performance gain established. |
| Strided request/service | Parent memory accounting does not model Saturn's direct-stride request channel separately. | Load request=`load_coeff × scalar_load_cost`; store request=`store_coeff × scalar_store_cost`; separate optional issue for 32-bit elements. `riscv.cc`, `vector_strided_*` records. i009 load=2/store=0/issue=0. | Separate load/store screening and hardware results; strided family GM 1.932x in final suite. |
| One-time loop entry | No Saturn direct-stride entry charge in parent loop setup. | Add configured `direct_strided_entry` through the target cost hook on a strided loop path; it is not multiplied by vector iterations. `riscv.cc` and cost recording in `riscv-vector-costs.cc`. i009=16. | Selected from compiler/codegen and hardware feedback; cost unit is not cycle-equivalent. |
| Loop control | Parent handles its ordinary scalar/vector loop-control terms. | Optional scalar IV, scalar backedge, and vector length-control corrections, guarded to direct-strided stores and fully-with-length loops. i009 disables all three. `riscv-vector-costs.cc`. | Earlier corrections crossed trip-count profitability boundaries and regressed some cases; retained as disabled parameters rather than asserted hardware facts. |
| Indexed access | Generic gather/scatter request cost. | Adds `indexed_setup_coeff × parent gather/scatter cost` per vector op; request remains `2 × parent gather/scatter cost` on Saturn path. `riscv.cc`. i009 setup=1. | Compiler hook evidence; no indexed workload gain was established in final benchmark suite. |
| Segmented/interleaved access | Parent segment-permute cost table for grouped records. | For aligned non-SLP NF2 contiguous loads only, residual=`max(0, estimated_elements−ceil(group_size×estimated_elements×element_bits/beat_bits))`; add residual coefficient once to first group field. Other groups retain parent table. `riscv-vector-costs.cc`. i009 residual=1. | NF2 hook reached while emitted `vlseg2e32.v` stayed unchanged. Expressiveness evidence only; field multiplicity and physical overlap remain limitations. |

The exact conditionals and parameter defaults can be inspected in the
[cumulative patch](candidates/saturn-comprehensive-v2/i009-cumulative.patch)
and its postimage-hash [manifest](candidates/saturn-comprehensive-v2/i009-cumulative-patch-manifest.json).
Relevant historical positive and negative records are retained in
[`hardware_review/characterization/`](hardware_review/characterization/),
the [optimization history](SATURN_OPTIMIZATION_HISTORY.md), the integrated
campaign, and the [raw CHIA trace archive](research_archive/raw-chia-outputs/).
