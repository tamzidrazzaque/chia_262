# Cycle-counter validation status

The proposed comparison against TracerV's beat `cycle` word cannot certify
Rocket core cycles on the accepted FireSim platform. The pinned
`TracerVBridge.scala` emits `trace_cycle_counter` in that word and increments
it only when `hPort.toHost.fire` accepts a trace token. Its progression is
therefore coupled to stream draining and backpressure, rather than to every
Rocket clock. The existing `tracerv-transport-smoke-v1` also failed its exact
retired-PC sequence check. We must not use either its beat counter or its
partial capture as an independent timing reference.

The pinned Rocket sources establish that `rdcycle` reads the active Rocket
`reg_cycle` counter; `mcountinhibit` resets to zero, and the counter advances
on active core clocks rather than retirement. Existing target results include
correct output readback, `fence iorw,iorw` around the timed boundaries, and
per-role 1x/2x/4x work-scaling passes. Those checks validate interval ordering,
completion, and counter progression. They do not independently cross-check
the counter's runtime enable state or compare it with an exposed target-clock
reference. Accordingly, campaign records continue to label historical cycle
rows exploratory and `hardware_cycle_semantics_verified=false`.

An accepted-platform, software-only measurement can be certified from the
counter's pinned RTL semantics plus the runtime ordering/completion/scale
gates; it cannot be certified by the TracerV field. If the project requires an
independent clock-source cross-check instead, the accepted platform exposes no
such counter. The remaining prerequisite is either (a) an explicit decision
that the source-grounded `rdcycle` definition and target gates satisfy the
measurement contract, or (b) a separately approved target configuration that
exposes an independent core-cycle reference. No accepted FireSim artifacts
have been modified.
