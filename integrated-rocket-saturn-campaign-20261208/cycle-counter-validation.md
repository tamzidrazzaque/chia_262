# Target-cycle validation decision

The proposed TraceRV comparison is rejected as a clock cross-check. In the
accepted pinned `TracerVBridge.scala`, the transmitted `cycle` word is
`trace_cycle_counter`, incremented only when `hPort.toHost.fire` accepts a
trace beat. It counts accepted stream handoffs and is subject to drain and
backpressure behavior. The existing transport smoke also failed its exact
retired-PC path check. Neither result can validate Rocket core cycles.

The bounded validation uses the accepted platform's implementation and its
existing target-side known-work scale gates. The pinned RocketChip audit at
[`rdcycle-rocket-semantics-20261204.md`](../../examples/rocket_cost_model/hardware_review/characterization/rdcycle-rocket-semantics-20261204.md)
shows that `rdcycle` reads Rocket's `reg_cycle` counter clocked by the active
core clock, rather than the retirement counter. The reset value of
`mcountinhibit` is zero. Runtime non-inhibition is checked empirically by
requiring the counter to advance proportionally with completed work.

Two existing accepted-FireSim datasets supply the bounded target check:

- `comprehensive-v2-mixed-target-results-20261207.json`: all 14 role/sample
  scale gates passed. For 8,192/16,384/32,768 units of known work, ratio2 was
  1.9922–1.9976 and ratio4 was 3.9867–4.1901.
- `comprehensive-structural-v2-threeway-target-two-boot-20261208.json`: all 8
  role/boot scale gates passed. Ratio2 was 1.9919–1.9968 and ratio4 was
  3.9831–4.1842.

The timed kernels also use `fence iorw,iorw` at their boundaries, observable
result readback, successful full-array correctness checks, and balanced role
order. QEMU intentionally fails the target scaling gate and is excluded as a
timing source. The bounded evidence therefore establishes that the accepted
target exposes an advancing active Rocket cycle counter and that the timed
intervals respect the expected work scaling. Relative target-cycle comparisons
can be marked valid when those per-run gates pass; they are not calibrated
GCC cost units or a cross-platform frequency claim.

No additional FireSim task or platform modification is required for this
validation. An independent external clock source is not exposed by the accepted
platform and is unnecessary for identifying the `rdcycle` counter's semantics.
TracerV is not used. Per-workload measurements still require fresh worker
admission, exact ELF and input identities, ordered fences/readback, correctness,
scaling, and balanced repeats. The historical data above remain exploratory
for their own workload/model comparisons and are not imported into the current
campaign performance table.
