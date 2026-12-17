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
