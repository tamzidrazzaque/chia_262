# GCC DIV/REM cost consumer audit

Status: source-grounded reachability audit; no patch or hardware run.

The current Saturn hook is narrow and reachable. In the pinned GCC snapshot, `riscv_vector_costs::adjust_stmt_cost` intercepts native `vector_stmt` costs for GIMPLE `TRUNC_DIV_EXPR` and `TRUNC_MOD_EXPR` only when the preexisting statement cost equals one. It then charges `issue + estimated_elements * element`. `estimated_elements` comes from `TYPE_VECTOR_SUBPARTS` through GCC's likely polynomial estimate, so it describes estimated vector lane capacity for that chosen type; it is not the runtime active VL.

The scalar statement path remains generic scalar integer costing. Thus the present knob changes the vector DIV/REM side without modeling Rocket's scalar divider service. The hardware/source evidence suggests a real asymmetry: the recorded Rocket source enables scalar divider early-out, while Saturn's vector iterative divider has no early-out and serial per-element backpressure. But source-to-accepted-AGFI identity is not proved, and N12's “full-width” inputs also change quotient class (quotient zero), so the present timing evidence cannot calibrate a universal scalar-versus-vector ratio.

A possible future model should retain distinct vector issue/service and scalar service terms. It must not pretend GCC knows runtime quotient distributions or convert cycles directly to cost units. First run the fixed-width quotient-class matrix and per-kernel scaling protocol described in the JSON record; then use compiler traces to establish whether a structural scalar/vector distinction is reachable and useful. No coefficient or source change is recommended by this audit alone.

Machine-readable source identities and the falsifiable experiment contract are in [`divrem-gcc-cost-consumer-audit-20261207.json`](divrem-gcc-cost-consumer-audit-20261207.json).
