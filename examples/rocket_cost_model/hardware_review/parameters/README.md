# Hardware-first audit of all 28 exposed GCC cost parameters

**Current goal:** optimize GCC costing for the existing accepted
`FireSimREFV256D128RocketConfig` image (one Rocket core, VLEN256/DLEN128),
keeping its image, matching driver and resolved hardware configuration fixed.
Hardware reconfiguration and new FPGA builds are outside this goal.
See [the canonical experiment goal](../../VECTOR_PLAN.md).

Status: all 28 specialist reports and all three independent verification passes complete. Substantive corrections were applied; GCC and reasoning reviewers also checked the final synthesis and reported no new substantive objections. This is source analysis, not performance validation.

This investigation excludes MCF/NAB timing and historical winning profiles as justification. It traces pinned GCC consumption and exact Rocket/Saturn source mechanisms. No compiler builds, workload runs, hardware changes or controller changes were made.

## Conclusions

Read [the reviewed conclusions and implementation priorities](CONCLUSIONS.md) first. They replace the earlier workload-led parameter suggestions with source-derived costing rules and explain why no universal new 28-number table is justified.

## Coverage

One specialist was assigned per parameter. Three additional independent reviewers challenge GCC semantics, hardware claims, and quantitative reasoning.

| Parameter | Existing default | Required modeling change | Specialist report |
|---|---:|---|---|
| `int_stmt` | 1 | Split by opcode and element-group demand; distinguish iterative division, multiply, ALU, masks and conversions. | [analysis](int_stmt.md) |
| `fp_stmt` | 1 | Split SIMD arithmetic, conversions, comparisons and iterative division; model dependency chains separately. | [analysis](fp_stmt.md) |
| `align_load` | 1 | Use useful bytes, 16-byte beat offset, request demand and vector memory path. | [analysis](align_load.md) |
| `align_store` | 1 | Use byte/request demand and data readiness; account for shared request egress and acknowledgments. | [analysis](align_store.md) |
| `unalign_load` | 2 | Audit legality and reached category; beat misalignment often belongs to align_load. | [analysis](unalign_load.md) |
| `unalign_store` | 2 | Audit legality and reached category; beat misalignment often belongs to align_store. | [analysis](unalign_store.md) |
| `gather_load` | 1 | Native RVV IFN bypasses this field; separate indexed-load cost from scalar_load surrogate. | [analysis](gather_load.md) |
| `scatter_store` | 1 | Native RVV IFN bypasses this field; separate indexed-store cost from scalar_store surrogate. | [analysis](scatter_store.md) |
| `segment_permute_2` | 1 | NF2: use EEW/VL/load-store transpose residual; verify conventional/SLP multiplicity, alignment category and legal tuple modes. | [analysis](segment_permute_2.md) |
| `segment_permute_3` | 1 | NF3: use EEW/VL/load-store transpose residual; verify conventional/SLP multiplicity, alignment category and legal tuple modes. | [analysis](segment_permute_3.md) |
| `segment_permute_4` | 1 | NF4: use EEW/VL/load-store transpose residual; verify conventional/SLP multiplicity, alignment category and legal tuple modes. | [analysis](segment_permute_4.md) |
| `segment_permute_5` | 1 | NF5: use EEW/VL/load-store transpose residual; verify conventional/SLP multiplicity, alignment category and legal tuple modes. | [analysis](segment_permute_5.md) |
| `segment_permute_6` | 1 | NF6: use EEW/VL/load-store transpose residual; verify conventional/SLP multiplicity, alignment category and legal tuple modes. | [analysis](segment_permute_6.md) |
| `segment_permute_7` | 1 | NF7: use EEW/VL/load-store transpose residual; verify conventional/SLP multiplicity, alignment category and legal tuple modes. | [analysis](segment_permute_7.md) |
| `segment_permute_8` | 1 | NF8: use EEW/VL/load-store transpose residual; verify conventional/SLP multiplicity, alignment category and legal tuple modes. | [analysis](segment_permute_8.md) |
| `permute` | 1 | Distinguish group-streaming slides from elementwise register gather/compress and selected lowering. | [analysis](permute.md) |
| `scalar_to_vec` | 1 | Distinguish absorbed scalar/immediate operands, real splats, insertion and heterogeneous construction; not vset cost. | [analysis](scalar_to_vec.md) |
| `vec_to_scalar` | 1 | Separate simple extraction, whole ordered reductions and epilogue work; preserve additive accounting. | [analysis](vec_to_scalar.md) |
| `gr_to_vr` | 2 | Separate materialized integer broadcasts/construction from absorbed .vx/.vi operands; qualify allocator reachability. | [analysis](gr_to_vr.md) |
| `fr_to_vr` | 2 | Separate materialized FP broadcasts/insertion from absorbed .vf operands; qualify allocator reachability. | [analysis](fr_to_vr.md) |
| `vr_to_gr` | 2 | Cost forced-one-element extraction and result synchronization; qualify allocator reachability. | [analysis](vr_to_gr.md) |
| `vr_to_fr` | 2 | Separate FP extraction from reduction recurrence; null-typed records may bypass this field. | [analysis](vr_to_fr.md) |
| `scalar_int_stmt` | 1 | Anchor simple ALU units; distinguish iterative MulDiv and vector-side helper work. | [analysis](scalar_int_stmt.md) |
| `scalar_fp_stmt` | 1 | Distinguish scalar FP operation classes and dependencies; result-type category can misclassify FP operations. | [analysis](scalar_fp_stmt.md) |
| `scalar_load` | 1 | Separate actual scalar-L1 work from native vector gather estimated-lane surrogate. | [analysis](scalar_load.md) |
| `scalar_store` | 1 | Separate actual scalar-L1 work from native vector scatter estimated-lane surrogate. | [analysis](scalar_store.md) |
| `cond_taken_branch` | 3 | Actual consumers are guards/peeling/outside-loop costs, not general body branch penalties. | [analysis](cond_taken_branch.md) |
| `cond_not_taken_branch` | 1 | Model outside-loop guard paths; runtime/static thresholds respond differently; inspect both. | [analysis](cond_not_taken_branch.md) |

Defaults in this table describe the existing implementation. Retaining one as a control does not establish it as a calibrated hardware cost. The source analysis does not justify selecting a universal new 28-number table.

## Independent reviews

- [GCC semantics](verify-gcc.md)
- [Hardware evidence](verify-hardware.md)
- [Quantitative reasoning](verify-reasoning.md)

## Primary-agent analytical model

[Provisional model and numerical examples](MODEL_DRAFT.md) records source-driven resource rules and their limitations for the reviewers to challenge. In particular, a request count or pipeline depth is not automatically a GCC cost or full instruction latency.

## Source identity

- Saturn `dfe75de2a8868d51d42c20612821431a9fcf645e`; Rocket `55bcad0f59436de98ea510334121de8546b9e9d7`.
- Source root: `<chipyard-source>`.
- GCC pinned revision `1b306039ac49f8ad91ca71d3de3150a3c9fa792a`; source `<gcc-source>/gcc`.
- Parent independently checked riscv.cc SHA-256 `9c1ba4428cf65b884ae5b19e7d267760f77d5f22db5eac02a85df3ce31304f4f`, matching the wrapper pristine hash.
- Original FPGA builder netlist was not independently recovered; these are pinned-source mechanisms, not measured dynamic workload bottlenecks. Outer Chipyard checkout has incomplete dependencies; exact L2/runtime memory timing remains unresolved.

Portable source aliases are documented in ../SOURCES.md.
