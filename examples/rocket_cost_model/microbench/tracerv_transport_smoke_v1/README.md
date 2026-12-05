# TraceRV retired-PC transport smoke

This is a guest-side validation of retired-PC stream transport and ordering. It
does not diagnose fetch, redirect, replay, or the cause of the Linux boot trap.
The ELF is bound by the fixed manifest to the exact compressed branch probe.

The trigger configuration uses TraceRV selector 2. In the pinned FireChip
TracerV RTL this selector matches exact retired-PC events: seeing the start PC
sets the trigger active; seeing the end PC clears it while active. It is not a
numeric address interval. The start event is the `jal` at `trace_call` (0x100b0),
and the stop event is its return site `trace_end` / `trace_return_pc` (0x100b4).
The probe body starts at 0x100e4, so its PCs are numerically greater than the
return PC even though the return is later in dynamic execution. That ordering
is intentional. The capture excludes the arming `jal`, includes the body and
the returned-to PC, and stops before the following Linux `write` setup.

Source review used the accepted Chipyard root pin
`19a07f6b8d4d1db81f5561d9aeceb2cdc43407fe` and FireSim pin
`b7927ea504c501194eaec3e993c415f2270170f8` in the manager's worker roots.
The relevant implementation,
`generators/firechip/goldengateimplementations/src/main/scala/TracerVBridge.scala`,
has SHA-256
`302a23c5873d1f21889e799b2578c7d6285a1db510467989b8a8881c5137db70`:
`triggerPCStart === trace.iaddr` arms and
`triggerPCEnd === trace.iaddr && triggerPCValVec(i)` disarms. Thus numeric
`start < end` is not the proof; exact dynamic event order is. The transport
validator checks the fixed retired-PC sequence, rejects forbidden branch
fallthroughs, duplicate/missing entries, malformed beats and nonmonotonic beat
counters. Even a passing trace only validates what the existing bridge and
collector returned; it cannot prove the physical fetch path that led to a
particular instruction.

The fixed assembly source and ELF/symbol byte audit are recorded in
`../generic_c_lane_v1/tracerv-transport-smoke-v1.json`. Hardware dispatch remains
gated on a freshly admitted exact stage and exclusive worker preflight.
