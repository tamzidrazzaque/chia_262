# cond_taken_branch

## Meaning and actual GCC reachability

The exposed default is **3**, mapped to `cpu_vector_cost::cond_taken_branch_cost` by `examples/rocket_cost_model/vector_cost_model.py:50-61`; allowed edits are integers 1–64 (`:72-82`). GCC's generic initializer independently supplies 3 (`G/config/riscv/riscv.cc:440`), and the member is declared at `G/config/riscv/riscv-protos.h:306`. Here `G=<gcc-source>/gcc`, pinned to revision `1b306039ac49f8ad91ca71d3de3150a3c9fa792a`.

`riscv_builtin_vectorization_cost` selects the tuning table or generic fallback (`riscv.cc:12474-12493`) and returns this member for `cond_branch_taken` (`:12533-12534`). This is an abstract vectorizer cost unit, normalized against generic scalar integer statement cost 1, not an architectural cycle or branch-misprediction latency. The same CPU member serves both VLS and VLA: selecting `common_costs` by vector mode does not affect this switch arm. `riscv_vector::costs::add_stmt_cost` multiplies the returned cost by count and records its region (`riscv-vector-costs.cc:1256-1294`). Branch entries have null vector type, so vector statement adjustments and lane scaling do not apply.

An exhaustive search of `cond_branch_taken` consumers finds the following relevant generic loop-vectorizer uses:

* `vect_get_known_peeling_cost`, `tree-vect-loop.cc:4566-4603`: one taken branch for each nonempty peeled prologue/epilogue when scalar trip count is unknown, followed by separate peeled statement costs.
* Outside-loop costing, `:4703-4705`: one taken branch in the vector prologue when loop versioning is required. Alias checks and trip-count computations are additional statement charges (`:4663-4700`).
* Peeling guards, `:4728-4823`: unknown alignment peeling can add one taken and one not-taken branch per peeled region. Known peeling with unknown trip count adds a taken charge only for a nonempty region. Partial-vector handling can eliminate the ordinary epilogue peel requirement.
* Scalar fallback overhead, `:5031-5048`: unknown-trip/versioned loops receive scalar outside costs. Versioning adds only the not-taken cost; unknown alignment peeling adds `2*T + NT`; other unversioned unknown-trip cases add `2*T`.

These feed vector prologue/body/epilogue totals and profitability thresholds (`:5052-5140`, `:5186-5200`). **No explicit taken-branch charge occurs in `vect_body` at these callers.** Thus this field does not price every scalar or vector loop backedge. Scalar iteration collection (`:1667-1737`) classifies relevant nonmemory statements, including any retained relevant GCOND, as `scalar_stmt`; irrelevant loop-control statements can be skipped entirely. Vector conditions/masks are also not automatically taken branches. This is neither an RTL branch-cost setting nor a predictor setting; it can change vectorization acceptance, runtime thresholds, and competing vector candidates through estimated outside overhead.

## Hardware interpretation

Let `C=<chipyard-source>`, `R=C/generators/rocket-chip`, and `S=C/generators/saturn`. Sources are pinned to Rocket `55bcad0f59436de98ea510334121de8546b9e9d7` and Saturn `dfe75de2a8868d51d42c20612821431a9fcf645e`.

The target is selected in `C/generators/firechip/chip/src/main/scala/TargetConfigs.scala:262-265`, composing `chipyard.REFV256D128RocketConfig`. `S/chipyard/SaturnConfigs.scala:33-37` installs VLEN=256, datapath=128, REF vector parameters, and `WithNHugeCores(1)`. The latter constructs ordinary Rocket tile parameters (`R/src/main/scala/rocket/Configs.scala:15-49`); Saturn copies in the vector attachment without changing the branch predictor (`S/src/main/scala/rocket/Configs.scala:12-39`). Tile defaults enable a BTB (`R/src/main/scala/tile/RocketTile.scala:40`). Its defaults are 28 BTB entries and a 512-entry, **one-bit** BHT with eight history bits, three used in its hash (`rocket/BTB.scala:13-25`). The source comment describing two-bit counters is not the instantiated default; actual one-bit updates assign the resolved direction (`:94-102`).

Rocket decodes one instruction per cycle (`rocket/RocketCore.scala:66-68,324`). In the frontend, a valid taken BTB response selects the predicted target (`rocket/Frontend.scala:198-216`); default next fetch is sequential (`:129-135`). BHT direction can suppress a conditional BTB prediction (`rocket/BTB.scala:301-320`). A warm, correctly predicted taken branch therefore does not inherently trigger recovery.

Actual direction is registered from the execution ALU comparison (`RocketCore.scala:667`). The memory-stage logic constructs the resolved next PC, compares it with the available younger PC, and asserts `take_pc_mem` on a wrong next PC (`:620-636`). That redirect kills decode/execute (`:609,:1076`), kills the instruction buffer (`:322`), requests the resolved PC (`:1078-1084`), and resets the frontend fetch queue (`Frontend.scala:91`). These are structural recovery costs. They do **not** prove a fixed three-cycle penalty: operand stalls, fetch alignment, queue contents, I-cache/TLB state, and redirect refill determine effective lost work. Predictor direction mismatch and actual wrong-next-PC recovery are separately represented (`RocketCore.scala:634-636`). Pipeline stage names cannot substitute for a measured marginal cost.

## Analytical examples and implications

For a repeatedly entered alias-versioned loop, assume disjoint arrays and a stable guard outcome. GCC adds `T` to vector prologue and `NT` to scalar outside overhead. Raising T by one increases the vector-minus-scalar overhead by one abstract unit, normally raising the profitable trip threshold. Once trained and resident, however, a taken guard can use the BTB target without recovery. The constant combines branch issue occupancy, frontend effects, and unspecified predictor state; it is not justified by assuming every taken guard mispredicts.

Conversely, consider an unversioned unknown-trip loop with no alignment prologue and length-based partial vectors eliminating scalar tail peeling. The scalar fallback bookkeeping can include `2*T`, while the vector path has no corresponding taken peel charge. Increasing T can then lower the runtime profitability threshold through larger scalar outside overhead; this does not establish that overall vectorization acceptance becomes easier. GCC explicitly warns that backend block layout can reverse assumed guard directions (`tree-vect-loop.cc:5024-5027`). One cannot interpret tuning T as uniformly discouraging vectorization.

For VLEN=256 and SEW=32, LMUL=1 gives at most eight elements per full vector iteration; LMUL=2 gives sixteen. Neither makes a guard eight or sixteen branches. Larger VF can amortize fixed setup, while short VL, masks, and dependent scalar guard operands change total runtime. Masked lanes do not multiply this field. A load-dependent guard can wait for its scalar producer before resolution; that dependency belongs in a contextual schedule, rather than being added indiscriminately to every taken branch. Cold target fetch or predictor conflict makes the same guard more expensive than its warm counterpart.

## Recommendation, interactions, and evidence limits

Retain **3 only as an uncalibrated control** pending evidence; hardware inspection supports no unique replacement integer or blanket increase/decrease. Prefer a contextual estimate `branch issue/frontend occupancy + P(wrong next PC)*incremental recovery + exposed operand/fetch delay`, applied to actual emitted guards with branch layout and predictor assumptions. Charge common work once; keep comparisons/address checks separate, and avoid counting the same exposed dependency or cache delay again through scalar loads and statements.

The strongest interaction is with `cond_not_taken_branch`, scalar statement costs, versioning checks, and peeling/partial-vector policy. Fully known unversioned loops with no peeling can have zero sensitivity to T. Changing T cannot repair missing loop-backedge accounting. Falsifying checks are emitted guard direction/count versus cost dumps, warm versus cold BTB/BHT behavior, redirects versus mere taken counts, and fetch misses/operand stalls surrounding those guards. These require separate future measurements; no benchmarks, builds, or hardware runs were performed. The original FPGA netlist remains unrecovered, so this is pinned-source configuration evidence, not independent confirmation of deployed RTL.

| Default | Hardware-supported direction | Numeric confidence | Proposed rule | Evidence limits |
|---|---|---|---|---|
| 3 | Context dependent; no blanket change | Low for any fixed integer | Retain control; model actual guards with prediction/recovery context | Abstract GCC units, layout assumptions, predictor/cache state, unrecovered FPGA netlist |

## Independent-review correction: runtime versus static profitability

The runtime condition above subtracts scalar outside cost (SOC), but GCC also computes a static profitability estimate using **+SOC**, then takes the maximum of static and runtime thresholds (G/tree-vect-loop.cc:5223–5275). A larger guard weight can lower the runtime threshold while raising the static estimate. Consequently no overall favor/disfavor conclusion follows from the runtime expression alone; inspect both thresholds and the applicable known-trip/estimated-trip gate. This correction supersedes any broader directional reading of the analytical examples.
