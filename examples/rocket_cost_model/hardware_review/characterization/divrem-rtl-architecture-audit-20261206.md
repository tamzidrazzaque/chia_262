# DIV/REM architecture audit: pinned Rocket + Saturn source

**Status:** source-grounded architectural findings; target timing interpretation
and bitstream-to-source identity remain limits. This audit does not promote a
GCC coefficient.

## Source identity

The audited accepted-platform source tree was read from the manager's pinned
Chipyard checkout. The verified pins are Chipyard `19a07f6b8d4d1db81f5561d9aeceb2cdc43407fe`,
Rocket Chip `55bcad0f59436de98ea510334121de8546b9e9d7`, and Saturn
`dfe75de2a8868d51d42c20612821431a9fcf645e`. Source blobs recorded in the
platform audit are Rocket `Multiplier.scala`
`a4882bd1ae4d8ee87f00c549bb0ffc4481cd18e7`, Rocket `Configs.scala`
`82642de931a09fcb79bcd5072eed58440cb86e9b`, Saturn `SaturnConfigs.scala`
`97e24501c505e3967a320e80936de7c59e2665d7`, Saturn `IntegerDivide.scala`
`34dcd79248332f7a3be1d7a592b8e00ee417335f`, Saturn `FunctionalUnit.scala`
`e8c99637272f75a835af33b3606ac913ef25fe75`, and Saturn `Parameters.scala`
`b9f004ca1e855d9b0397c3ae02ba743b202cdfe1`.

The target configuration is `FireSimREFV256D128RocketConfig` composed with
`REFV256D128RocketConfig`, which uses `WithRocketVectorUnit(256, 128,
VectorParams.refParams)` and `WithNHugeCores(1)`.

## What the source establishes

1. **Scalar Rocket division has operand-sensitive early-out.** In Rocket's
   `WithNHugeCores`, `MulDivParams` sets `divEarlyOut = true`; `divUnroll`
   remains its default 1. `Multiplier.scala` computes the early-out position
   from the most significant bits of the divisor and dividend/remainder
   (`divisorMSB`, `dividendMSB`, `eOutPos`) and can advance the iteration count
   before the quotient loop. The iterative restoring divider otherwise
   generates one quotient bit per cycle when `divUnroll=1`. Scalar `DIVW` /
   `DIVUW` requests use `DW_32`; `halfWidth` recognizes that mode for the
   64-bit Rocket unit. Signed operations also enter input/output sign-fixup
   states when required.
2. **Saturn maps vector DIV, DIVU, REM, and REMU to an elementwise iterative
   FU.** `IntegerDivideFactory.divInsns` tags all eight vector VV/VX forms as
   `elementWise`; `insns` marks the FU operations iterative. `refParams` selects
   `VectorIssueStructure.Shared`. `integerFUs` includes one
   `IntegerDivideFactory`, so the shared integer sequencer has one such divider
   FU in this configuration.
3. **The vector FU instantiates a 64-bit `MulDiv` without scalar early-out.**
   `IterativeIntegerDivider` constructs `MulDiv(MulDivParams(mulUnroll = ...),
   64, 1)`. The vector configuration's divider therefore inherits
   `divUnroll=1`, `divEarlyOut=false`, and granularity 1 from `MulDivParams`
   defaults. It explicitly sets each request's `dw = DW_64`, including
   operations whose architectural vector SEW is 32. Operands are selected from
   vector elements and sign/zero-extended according to decoded operation and
   source EEW before entering this request path.
4. **Elementwise sequencing advances one element at a time.** The common
   sequencer computes `next_eidx = eidx + 1` for `elementWise` instructions.
   The iterative FU stalls while a request is not ready or the active result is
   not last. This is consistent with one iterative divide request per active
   vector element, not a bank of independent parallel dividers.

These facts predict a large vector penalty for short-operand classes: even a
32-bit vector element enters a 64-bit non-early-out iterative divider, while a
scalar `DIVW`/`DIVUW` can use a 32-bit request and Rocket early-out. For full
width scalar inputs, scalar early-out may save fewer quotient iterations, so
the relative cost can differ. This explanation is consistent with the
observed N=12 small-operand versus full-width interaction; it is not itself a
measurement of divider latency or a proof that all scalar loops are faster.

## What is not established

- A Chisel source pin is not a cryptographic proof that the accepted AGFI was
  elaborated from these exact sources. Treat the RTL-to-image binding as
  unproven.
- The source explains configured iteration behavior but does not certify
  `rdcycle` boundaries, interrupt effects, clock relationships, or whether the
  benchmark completion witness covers every outstanding result/store.
- Two exploratory boots do not establish generality, and worker/order effects
  remain possible.
- Runtime operand magnitude is normally not visible to GCC's static
  vectorizer. The small-operand result does not justify an unconditional
  element penalty based on an assumed input distribution.

## Falsifiable follow-up

Use the existing DIV/REM C kernels and exact accepted compiler. Build matched
scalar and RVV roles while changing only one factor per comparison: operation
(DIV versus REM), signedness, element width, operand high-bit distribution,
dependency (dependent recurrence versus independent lanes), and trip count.
Include short N=12 plus long N=128/256/1024 where the vector loop amortizes
setup. The small-operand treatment should show a larger scalar advantage than
full-width inputs if scalar early-out is responsible; the gap should shrink
when scalar operand magnitudes force nearly full-width iteration. If the gap
does not track the configured scalar early-out opportunity, this explanation
is weakened.

For each role, retain full-array correctness, disassembly, exact ELF/compiler
identity, warm-up, balanced order, repeated samples and independent boots.
Record per-role scaling and completion gates; do not treat a global counter
control as validation of every vector kernel. Keep raw and adjusted values,
and mark any failed role gate invalid rather than discarding its evidence.
Compare against Rocket-tune stock, the Saturn parent, and individual DIV/REM
cost candidates before integrating. Ask CHIA to decide whether a useful
compile-time distinction can be grounded in operation width or legal compiler
knowledge; do not feed it runtime distributions as if they were statically
known.

## Source navigation

- Rocket `Configs.scala`: `WithNHugeCores`, lines 15–29.
- Rocket `Multiplier.scala`: `MulDivParams` defaults and minimum latency, lines
  32–43; 32-bit request handling, lines 77–85; sign-fixup states, lines 92–104;
  iterative quotient loop and optional early-out, lines 129–159.
- Saturn `SaturnConfigs.scala`: target configuration composition, lines 33–37.
- Saturn `Parameters.scala`: `refParams` shared issue structure, lines 20–36;
  one integer divide FU in `integerFUs`, lines 137–148; shared sequencer
  organization, lines 195–205.
- Saturn `IntegerDivide.scala`: operation classification, lines 30–47;
  request construction, operand extension, `DW_64`, and stall behavior, lines
  42–83; response/write path, lines 122–128.
- Saturn `Sequencer.scala`: elementwise index increment, lines 46–54.
- Saturn `ExecuteSequencer.scala`: advances the element index, lines 359–361.
