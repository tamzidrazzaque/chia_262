# Saturn guest Linux kernel-panic investigation

**Status: active; initiating fault not identified.** The strongest current
cross-case hypothesis is incorrect instruction-length/next-PC or redirect
state placing execution at the second halfword of a 32-bit branch. This is a
specific, testable hypothesis supported by two independently bound kernel
sites, not an established cause or RTL diagnosis. This report separates
guest boot failures from compiler-workload outcomes. Raw UART, manager logs,
images and task receipts stay private on the manager/scratch; only sanitized
findings and hashes belong here.

## December 4 boot failure and s114 correctness discriminator

### Current s114 cause assessment

The failure is associated with the GCC-generated vector loop becoming
reachable at N=64, but no single instruction or operation class has been
isolated. The exact source bounds are `0 <= j < i`: stores to `aa[i][j]` are
strictly below the diagonal and loads from `aa[j][i]` are strictly above it.
The two address sets are disjoint in one iteration. A loop-carried
store-to-later-load equality would require both `i > j` and `j > i`, so the
source-level C loop has no such dependence. This static fact does not show
that GCC recognizes the separation or that transformed code preserves it.

The earlier explicit sequence-isolation target test passed all six cases:
strided copy, contiguous copy, dual load without FP, contiguous FP add,
combined in-place matched, and combined in-place. The later long-stride/tail
test passed eight full-array checks at outer counts 40–47 using
`vlse32.v`, `vle32.v`, `vfadd.vv`, and `vse32.v`. Thus a strided load, FP add,
store, tested combined sequence, or those tail lengths alone were not
sufficient to reproduce the failure in the tested explicit kernels. Those
controls do not reproduce the exact GCC address scheduling, runtime
versioning, register allocation, or repeated outer-loop state. They do not
explain the earlier s114/s2102 simulator timeouts.

The next useful discriminator is local and compiler-focused: audit the exact
N=64 GCC vectorizer dump for runtime alias checks and the selected body range;
then compare the complete issue3 dataflow against the scalarized issue4 ELF
and the explicit control. A new hardware test is not justified until this
audit identifies one concrete differing instruction/dataflow hypothesis.

A second `direct-strided-entry-v1` attempt on worker1 panicked in Linux before
the guest runner entered. The failure occurred at guest uptime 0.657296 s in
`S10mdev`, process `mdev`, with cause 2, EPC `ffffffff80060004`
(`do_raw_spin_unlock+0x88/0x11e`), badaddr `0x00000000000f0007`, and status
`0x0000000200000120`. The trace passes through `walk_component`,
`link_path_walk`, and `path_openat`. No benchmark ELF started and there are no
correctness or target-cycle rows. The exact private UART is retained with
SHA-256 `2881ddb9acba169c02c1741af302bc2f13ee197c3b95227d39a156cf839adf3e`;
the sanitized attempt record is
[`direct-strided-entry-v1-worker1-sample002-boot-panic-20261204.json`](hardware_review/characterization/direct-strided-entry-v1-worker1-sample002-boot-panic-20261204.json).
The wrapper returned 0 after the reviewed exact-driver cleanup; that is not a
successful benchmark status.

In parallel, worker2 completed the explicit-RVV s114 DIM256/stride1024
correctness sweep for inner counts 40–47. The exact instruction sequence was
`vlse32.v`, `vle32.v`, `vfadd.vv`, `vse32.v`; all eight cases matched the full
array oracle, and the guest shut down cleanly. The record is
[`s114-tail-sweep-v3-hardware-20261204.json`](hardware_review/characterization/s114-tail-sweep-v3-hardware-20261204.json).
It is a correctness diagnostic with zero timing rows. Combined with the
previous six explicit-RVV sequence cases, this weakens the claim that those
operations in isolation or a simple long-stride partial tail are sufficient
to reproduce the bounded GCC mismatch. It does not test GCC's exact N64 loop,
including its loop guard, register allocation, alias context, repeated
in-place updates, and surrounding scalar paths.

The bounded GCC hardware result remains the key correctness failure:
scalar and Saturn issue4 (which scalarizes) match the oracle at N16/32/64;
stock vector output differs at all tested sizes; Saturn issue3 agrees at
N16/32 but fails and varies at N64, where its vector body becomes reachable.
All cycle data from that batch are invalidated by cross-role correctness
failure. This associates the failure with the generated vector path but does
not identify whether a particular memory operation, FP add, dependency,
vector register lifetime, compiler assumption, or hardware behavior is at
fault.

The next bounded engineering step is local and read-only: compare complete
issue3 N64 and issue4 scalar functions against the explicit diagnostic. Inspect
AVL/VTYPE, vector loop bounds, address increments, register defs/uses across
load/add/store, alias/dependence assumptions, and scalar prefix/fallback/tail.
Do not dispatch another diagnostic unless this comparison produces a concrete
falsifiable instruction-level distinction. This evidence does not explain the
historical multi-hour TSVC timeouts.

## December 3 recovery: VLS sample-1 panic at a second kernel site

The previously staged r5 arithmetic VLS pair was dispatched once on worker 2;
it is consumed and must not be retried. Infrasetup completed against the
accepted bootbinary, but Linux panicked at guest uptime 0.319963 s, before the
workload-init marker. PID 51 (`mkdir`) trapped in `vfs_statx+0x4e` with cause 2,
`sepc=ffffffff801c4e50`, `stval=0x67110007`, and
`sstatus=0x0000000200000120` (VS Off). It produced no correctness results or
benchmark timing. The manager return code 0 reflects guarded cleanup; it is
not a successful benchmark completion. The exact attempt is bound by:

- stage `arithmetic-autovec-boundary-cycle-v2-fresh-20261202-001`, sample 1;
- workload ID `arithmetic-autovec-boundary-cycle-v2`;
- stage-plan SHA-256 `003f9a2f262de4bf48e1800971a9822f68bc7d383c0a2e28a79d456a60736d50`;
- image ID `5f675ed8800c27c3e965e14ea98222dd5aee07cb34bb29246708631163c7150e`;
- rootfs SHA-256 `10ddb2afdda3c434acd1815cdc2bff9b6def7154a058beff69229788012d3e74`;
- accepted bootbinary SHA-256 `dbdf30cae7e8c88d3242c24a97591582686a0dbcc985b8b9cf34a72739673eb8`;
- parent/candidate ELF SHA-256 `f527a62c54ba08382583d308416fb73efa3ada8196cb0c90247614d03b4b1ef2` / `a356946231e2844be21ca10e073663ff2d9d2fbe595955b633953817de525c23`;
- plan, image, completion, watchdog, UART and postflight copies are privately
  preserved under `/scratch/trazzaque/Corey/research-vls-v2-pilot-failure-20261202/`;
  the private evidence-index SHA-256 is
  `92dd928a2e2f071038e16bd88d782d35d18c63a1c0076253eaac3b8cdc6c34b2`.

The UART register dump gives `a4=ffffffffd8814f2800`, a negative signed RV64
value. The debug ELF is
`/scratch/trazzaque/Corey/research-tracerv-smoke-20261203/br-base-bin-dwarf`,
SHA-256 `101183a5d06b1768b81aa9cd288b45f120c02e5d5d0ac98893b98fff1ea49fbf`,
Build ID `25ed3bed30b4a98022286f161bca7e129cbb765c`. The separate provenance
check bound its allocated code sections to the accepted bootbinary. At
`vfs_statx+0x4c`, the instruction bytes are `63 54 07 00`, a 32-bit
`bge a4,zero,+8`; its target is `+0x54`, while a not-taken sequential path
should continue at `+0x50`. The reported EPC is `+0x4e`, the second halfword
of that branch. If this branch was the dynamic predecessor, the negative `a4`
makes the branch not taken, so neither the taken target nor ordinary
fallthrough reaches `+0x4e`. Bytes beginning at the reported EPC are
`07 00 11 67`, matching `stval=0x67110007`; this decodes as an unordered
indexed four-field vector load (`vluxseg4ei8.v`) if those are the fetched
bits. With VS Off, executing that vector instruction in S-mode explains the
illegal-instruction trap once the hart is at the EPC.

This is a second site and process from the `kernfs_get_inode+0xa8` failures
during `find`/`mdev`. It strengthens the branch-interior/length-state
hypothesis, but does not reveal the dynamic predecessor, prove which bits
were fetched at runtime, or identify the initiating redirect/fetch event.
`a4` may have been unrelated if the BGE was not dynamically executed. The
accepted kernel source carries a decoded instruction's `rvc` metadata into
pipeline registers and uses it to choose between sequential `pc+2` and
`pc+4`; stale or incorrect length metadata could therefore produce a
two-byte next-PC error. That source-level possibility is not evidence that
this state was wrong in the failed run. TraceRV's prior capture failed its
strict expected-PC sequence (1/13), so it supplies no dynamic predecessor
evidence. Do not change or relax that trace result to make this hypothesis
appear confirmed.

Worker 2 passed idle postflight after the exact task was stopped. The later
read-only preflight on both workers passed (worker 1 idle with about 3.36 GB
free; worker 2 idle with about 33.18 GB free); these are availability checks,
not a new dispatch authorization. Worker 1 is too space-constrained for a
large guest transfer at this checkpoint.

## Current two-worker comparison

The same frozen DIV/REM v2 bundle was staged through the admitted generic-C
FireMarshal path on both workers, with the accepted AGFI, driver, bootbinary,
and base rootfs. Each stage built a separate 1-GiB **disk** rootfs; this does
not imply 1-GiB guest RAM. The resulting images are not byte-identical
controls.

| Attempt | Outcome | Evidence |
|---|---|---|
| Worker 1, image `8683e46b…`, rootfs `a5660838…` | Linux panicked before workload dispatch during `/etc/init.d/S10mdev`; PID 81 `find`, guest uptime 0.889301 s. Cause 2 at bound `kernfs_get_inode+0xa8`, `sepc=ffffffff80232224`, `stval=0x85260207`, `sstatus=0x0000000200000120`; saved `a4=0`, `ra=ffffffff802329ae` (`kernfs_dop_revalidate+0x38`). No workload/counter rows. Exact task was stopped through reviewed cleanup and postflight confirmed idle. | Private UART SHA-256 `ec58a23e9f8139fe51f4e75f137ac05602f46b66371082ad7cc0d54077c4460b`; postflight SHA-256 `af8257b222cfa79b504b1f39eb4bc51914cb9b756aa65983523584898abca9d4`. |
| Worker 2, image `807dc455…`, rootfs `cdceecbe…` | Linux reached `S99run`; all 10 ELFs passed correctness and collection, UART reported `*** PASSED ***`, and guest shut down cleanly. N=8 produced all 80 rows for each of five roles. N=256 lacked a complete matched set because the Saturn-scalar role failed the counter-scale sanity gate; that role emitted no timing rows. | Private raw UART SHA-256 `573ef462588460646f60afd2868ec9a66298a3fe17cec8a118a7dac2631f4414`; worker2 evidence receipt SHA-256 `8c2a1814eee36038ba22f71e12a359a2e4f7ac8b4f0d2e3e4e522ece38603966`. |

The two rootfs manifests each contain 2,141 logical entries and differ only
in `/root/saturn-generic-c/run.sh` and `stage-identity.json`; the script
difference is the generated identity JSON. `/etc/inittab`, rcS, `S10mdev`,
BusyBox, the `find` symlink target, bundle manifest, and probe match. The exact
rootfs hashes are shown above. This rules out those startup/payload content
differences as an explanation for this pair, but does **not** isolate physical
worker effects from run-to-run divergence: there was one attempt on each
worker, and the task rootfs images were separately built. No evidence here
justifies a worker reliability claim.

Both task configurations used the same accepted AGFI
(`agfi-012e92467d7d2149a`), driver (SHA-256 `5d3353ea…`), and bootbinary
(SHA-256 `dbdf30ca…`). They differed in worker, FireSim root (worker1's
isolated pinned root versus worker2's shared root), stage/image ID, and rootfs
hash. Thus the worker1 panic versus worker2 success is confounded across
execution environment and image instance; it does not show that one worker or
one filesystem caused the outcome.

The broader guest comparison is also mixed: VLS sample 1 panicked before
dispatch, while TSVC s2102 reached its init dispatch marker on the same worker,
AGFI and accepted driver. Generic-C stride-176 reached kernel execution, and
the later generic-C DIV/REM worker2 task passed correctness and shut down.
These successes show the accepted platform can boot and execute other task
images; they do not identify which VLS/s116 image detail triggers the panic.

The failed worker1 attempt is a boot failure, not a benchmark failure or
performance sample. The worker2 N=8 measurements are preliminary target
measurements; counter-boundary validity and between-boot reproducibility
remain open.

## December 3 worker-2 repeat

A fresh sample-002 image using the exact same frozen DIV/REM v2 bundle also
panicked before workload dispatch, this time during `S10mdev` in PID 80
(`mdev`) at guest uptime 0.897294 s. Its UART SHA-256 is
`7dcb2bafb6c9ce931d70780db69dea1005fab562e682867812fa6bcac6297aeb`; the raw
UART and manager receipts remain private. Its tuple matches the prior
worker-1 failure (cause 2, `kernfs_get_inode+0xa8`, EPC `ffffffff80232224`,
trap word `0x85260207`, SSTATUS `0x0000000200000120`, VS Off), but the UART is
not byte-identical, and the process differs (`mdev` versus `find`). The guest
did not launch the benchmark: no correctness or target-cycle rows exist.
FireSim's manager returned 0 after the reviewed exact-driver cleanup, while
result sync returned rsync code 23 because no runner result directory existed.
That manager return is not a successful workload result.

The fresh image's complete logical file manifest was compared read-only with
the prior successful worker-2 image and prior failed worker-1 image. Each has
2,141 entries; only the generated `/root/saturn-generic-c/run.sh` identity line
and `stage-identity.json` differ. Excluding that line, `run.sh` hashes match;
the bundle manifest and startup files (`inittab`, `rcS`, `S10mdev`, `S99run`,
BusyBox) are identical. This rules out differences in those hashed startup/payload **file contents**
among the three images, but not ext4 physical layout, boot-time state or
execution variation. Worker 2 succeeded once and panicked in another attempt;
worker 1 also panicked. The outcomes vary across these three attempts, but this
does not establish intrinsic nondeterminism or reveal the initiating event. See the full
[sample-002 record](hardware_review/int-divrem-v2-repeat-20261203.md) and its
[machine-readable evidence](hardware_review/characterization/int-divrem-v2-worker2-repeat-20261203.json).

The existing trap/next-PC analysis is unchanged: saved `a4=0` means the bound
branch at `+0xa6` is not taken and should continue at `+0xaa`, rather than
`+0xa8`. The invalid RVV instruction explains why a trap occurs once execution
is at that address; it does not explain how the PC reached the interior
halfword. No RTL cause is established. Do not retry this workload or use this
attempt as DIV/REM cost-model evidence.

## Fault decoding and recurring signature

The worker1 UART reports `status=0x0000000200000120`, `badaddr=0x85260207`, and
`cause=2`. Read-only source inspection of the matching Linux kernel establishes
that trap entry saves CSR_STATUS/EPC/TVAL/CAUSE as `pt_regs.status/epc/badaddr/
cause`, and `__show_regs` prints those fields. For this non-M-mode kernel,
`CSR_STATUS/EPC/TVAL/CAUSE` map to SSTATUS/SEPC/STVAL/SCAUSE. Thus this is
saved `sstatus` (VS bits `[10:9]` Off), `sepc`, `stval`, and `scause`, not a
guess from the UART labels. Trap entry captures the pre-clear status while
clearing FS/VS for kernel execution. Saved `sstatus` also has SPP=1, consistent
with a trap from supervisor mode. The trap value decodes as opcode `0x07`,
`nf=4` (five fields), `mop=01` (unordered indexed), `vm=0`, `vs2=v18`,
`rs1=x12`, `width=000` (8-bit index elements), and `vd=v4`: masked
`vluxseg5ei8.v` indexed segmented-load class. It is not an FP load; complete
instruction legality also depends on vector type/group constraints. RISC-V
allows `stval` on an illegal-instruction trap to report the instruction bits;
here Linux's reported value and the accepted kernel bytes agree.

On the manager, the accepted bootbinary is
`br-base-bin`, SHA-256
`dbdf30cae7e8c88d3242c24a97591582686a0dbcc985b8b9cf34a72739673eb8`.
The manager-side FireMarshal sibling debug ELF `br-base-bin-dwarf` is SHA-256
`101183a5d06b1768b81aa9cd288b45f120c02e5d5d0ac98893b98fff1ea49fbf`,
Build ID `25ed3bed30b4a98022286f161bca7e129cbb765c`. This is the same content
as `boards/default/linux/vmlinux` (same SHA-256 and Build ID). Its relationship
to the accepted boot image was checked byte-for-byte.
Kernel `Image` from source commit
`67bc4513761f09952a5d5f5c899630ed91ce6442` is 19,870,720 bytes, SHA-256
`b3e5a5c76e3030c45dc36f76af58828058f6dcb564aea49a0e9c8da75b2d2c29`. The
accepted bootbinary's embedded Linux payload begins at offset `0x2d000` and
is 19,870,728 bytes: its first 19,870,720 bytes exactly match `Image`, with
eight trailing zero-padding bytes. All 21 allocated, file-backed `vmlinux`
sections match the corresponding Image addresses with zero mismatches; the
sorted section-hash manifest is SHA-256
`adb0d5caa80a1cae8f21484e43c8883071c33b0cffc9608028cd593d46ebbf7a`. This
binds symbols and disassembly to the kernel code that booted; it is not merely
a sibling-filename association. `kernfs_get_inode` begins at
`ffffffff8023217c`; the
logged EPC is exactly `+0xa8`. At `+0xa6` the accepted code has a 32-bit `blt`
(`0x02074d63`); at `+0xaa` it has compressed `mv a0,s1` (`0x8526`). The
instruction bytes beginning at the reported EPC `+0xa8` therefore form
`0x85260207`, matching both saved `stval` and the UART dump. If decoded at that
PC under a legal vector type, the word is the indexed segmented-load class
above. This static payload comparison proves which Linux code image was
packaged, not that runtime DRAM/I-cache bytes or the fetch/PC path remained
uncorrupted during execution.

The Linux source paths that establish the CSR mapping are
`arch/riscv/kernel/entry.S:51-66`,
`arch/riscv/include/asm/csr.h:420-427`,
`arch/riscv/kernel/process.c:44-54,76-77`,
`arch/riscv/kernel/traps.c:154-176`, and
`arch/riscv/include/asm/ptrace.h:14-50` in the bound FireMarshal Linux tree.
The exact panic decision is in pinned
[`traps.c`](https://github.com/torvalds/linux/blob/67bc4513761f09952a5d5f5c899630ed91ce6442/arch/riscv/kernel/traps.c);
the interrupt-context predicate and its documented meaning are in pinned
[`preempt.h`](https://github.com/torvalds/linux/blob/67bc4513761f09952a5d5f5c899630ed91ce6442/include/linux/preempt.h).
The caller's documented context is in pinned
[`kernfs/inode.c`](https://github.com/torvalds/linux/blob/67bc4513761f09952a5d5f5c899630ed91ce6442/fs/kernfs/inode.c).
The accepted kernel's bytes, saved `stval`, saved `sepc`, and status now agree:
the hart trapped at the actual bytes `0x85260207`, with VS Off, during Linux
`find` in `S10mdev`. In S-mode that instruction should raise illegal-instruction
while VS is Off, so the trap itself is architecturally expected if the CPU
really fetched/decoded this word at that PC. With the C extension, PC `+0xa8`
is 2-byte aligned and legal; it is not an instruction-address-misalignment
trap. For the bound `blt` at `+0xa6`, the expected not-taken next PC is `+0xaa`
and taken target is `+0xe0`, not `+0xa8`. The panic register dump has `a4=0`,
so the branch condition is false and its correct fallthrough is `+0xaa`. Rocket
forms that non-taken sequential next PC using the decoded RVC/instruction-length
bit: a stale or incorrect `RVC=true` value would produce exactly `+0xa8`.
This makes the RVC/next-PC path a specific, falsifiable leading hypothesis,
but the trap capture has no RVC bit or frontend history, so it does not prove
that this is the defect. No symbol, direct B/J
target, or relocation points to `+0xa8`; an indirect return/transfer remains
possible and the static scan does not inspect runtime-computed targets. The
source-grounded candidate is stale fetch/redirect state or wrong RVC metadata
associated with the branch; runtime text, memory, or other state corruption
remain possible. Do
not describe this as a fault caused by the DIV/REM workload: it happened in
Linux startup before workload launch.

The UART's complete integer-register dump is retained here so the branch
operand and surrounding context can be reviewed (register names follow the
kernel's RISC-V dump):

```text
ra=ffffffff802329ae  sp=ffffffc80058ba40  gp=ffffffff812f26f8
tp=ffffffd8814f3c00  t0=ffffffc80058bcb8  t1=0000000000000073
t2=ffffffff80c00500  s0=ffffffc80058ba70  s1=ffffffd880501e58
a0=ffffffd880068088  a1=0000000000000000  a2=0000000000000073
a3=0000000000000000  a4=0000000000000000  a5=ffffffd880069000
a6=0000000000000000  a7=0000000000000073  s2=ffffffd880068088
s3=ffffffd880069880  s4=000000000000002e  s5=0000000000200000
s6=0000000000700000  s7=fffffffffffffff6  s8=0000000000000002
s9=ffffffd88028e02d  s10=ffffffc80058bbd0  s11=000000000000002f
t3=ffffffd8805066c0  t4=0000000349281a4a  t5=ffffffc80058bc14
t6=ffffffd88028e021
```

The panic suffix adds another clue, with an important assumption. At the exact
Linux commit, `arch/riscv/kernel/traps.c` emits `Fatal exception in interrupt`
on the `in_interrupt()` branch after `die()` handles the oops.
`in_interrupt()` checks NMI, hard-IRQ and soft-IRQ counts; Linux documents
that it also returns true when bottom halves are disabled. If this source
path executed correctly, the kernel observed one of those context bits while
handling the exception. But because this investigation is already examining
possible control-flow corruption, the literal alone does **not** prove that
the condition was true: execution could have been diverted within the panic
path too. It also does not prove a hardware IRQ caused the bad PC. The UART
does not include raw `preempt_count` or interrupt nesting state, so capture
those values directly at first exception entry and again at panic time.
Separately, `scause=2` has its interrupt flag clear and identifies a synchronous
illegal-instruction exception; the suffix is not the reported trap cause.
The bound `fs/kernfs/inode.c` documents `kernfs_get_inode()` as kernel-thread
context that may sleep, and this trace reaches it through the `find` syscall's
pathname lookup. That makes a genuinely active hard/soft interrupt context
unexpected at this point; however, `in_interrupt()` also includes BH-disabled
state, and the stack trace alone cannot establish which count bit was set.
This strengthens the case for capturing the task's `preempt_count` and IRQ/BH
state, but does not prove that the counter itself was corrupted. Independent
Linux review confirms that ordinary syscall-to-VFS/kernfs lookup should run in
sleepable task context; the illegal-instruction trap itself does not normally
increment IRQ accounting. Merely having SIE cleared or a pending softirq is
not enough to make `in_interrupt()` true. If the panic branch ran as compiled,
its context result is unexpected for this call path; the captured evidence
cannot tell whether IRQ/softirq/BH state was already wrong or panic-handler
control flow itself was affected. Also record `in_serving_softirq()`, task vs
IRQ-stack bounds, and IRQ entry/exit context around the first trap.

For `vluxseg5ei8.v`, `ei8` specifies the index element width, not the loaded
data SEW. Indexed-load data width depends on `vtype`; the saved VS-Off state
does not establish that width. Do not infer 8-bit loaded data from the mnemonic.

The same UART tuple (`cause=2`, reported `kernfs_get_inode+0xa8`, EPC
`ffffffff80232224`, trap `0x85260207`, PID 81 `find` during `S10mdev`) appears
in the prior TSVC s116 retry and Dec 1 MCF/V4 role-3 startup failure. Their
different workload overlays and the current DIV/REM payload share the same
accepted base bootbinary hash. The worker2 run using the matching generic-C
startup/payload content completed the workload. This is a recurring,
non-universal trap signature with a now-verified current kernel mapping;
historical images still need their own kernel identity checks, and the few
attempts do not establish one initiating cause or a failure rate.

Other historical failures have related halfword-PC / illegal-instruction
symptoms, but their trap words do not all decode the same way. The earlier
description of `0x60e20207` as an FP-load encoding was incorrect: its opcode is
vector memory (`0x07`), EEW=8, NF=4 fields, unit-stride mode, and lumop=14,
which is a reserved unit-stride subencoding. `0x67110007` decodes as an
unmasked unordered indexed four-field load with EEW8 indices
(`vluxseg4ei8.v`) if those are the fetched bits. These are trap-word decodes
only; the older kernel images are not yet individually bound to exact
ELF/debug provenance.

| Case | Reported fault |
|---|---|
| VLS role sample 1 | Guest completed infrasetup, then panicked before workload dispatch: PID 51 `mkdir`, `vfs_statx+0x4e`, cause 2, EPC `ffffffff801c4e50`, `stval=0x67110007`, VS Off, guest uptime 0.319963 s. Bootbinary SHA `dbdf30ca…`, rootfs SHA `10ddb2af…`; private UART SHA `0596abb4…`. The bound ELF has a 32-bit `bge a4,zero,+8` beginning at EPC-2; saved `a4` is negative, so if this was the dynamic predecessor, correct fallthrough is EPC+2 (`vfs_statx+0x50`), not the recorded EPC. This is consistent with a branch+2 control-flow/length anomaly but does not establish the predecessor or cause. VLS sample 0 is separate: it failed before guest launch because the descriptor and FireSim task used different source roots. |
| TSVC s116 sample/retry | Two distinct rootfs overlays (`1c908cb4…`, `680a172e…`) over base rootfs `593aacae…`, accepted bootbinary `dbdf30ca…`; both panicked before dispatch. The current coordinator record says retry-03 matches the worker1 tuple (`cause=2`, EPC `ffffffff80232224`, stval `0x85260207`, PID 81 `find`), but the first sample has no exact trap tuple in the sanitized inventory. |
| MCF role 3.2 / retry | `kobject_get+0x30`, EPC `ffffffff8078cc5a`, trap `0x60e20207`, cause 2; decodes as reserved unit-stride vector segment-load subencoding (lumop=14); EPC was recorded two bytes into a 32-bit branch in an unbound kernel disassembly. |
| NAB stock-vector qualification | `vfs_statx`, EPC `ffffffff801c4e50`, trap `0x67110007`, cause 2; decodes as `vluxseg4ei8.v` if fetched, with EPC recorded at a halfword offset in an unbound kernel disassembly. |
| Role-2 diagnostic boot | `kobject_get+0x30`, EPC `ffffffff8078cc5a`, trap `0x60e20207`, cause 2; same word as MCF, failed before workload and produced no role-2 core. |
| TSVC s2102 sample 003 | Timed out before validated workload rows; it is not recorded as this panic signature. |

Do not symbolize these older PCs against the convenient local
`/scratch/.../SLICE/.../vmlinux`: its recorded Build ID and symbol addresses do
not match the manager's accepted image. Each exception needs its own
hash-bound kernel ELF/debug-map provenance. The current accepted kernel
mapping is byte-validated as described above; do not assume historical MCF or
NAB panics used the same kernel image without their own receipts.

## Prior evidence and hypotheses

The earlier [`BOOT_CAUSAL_AUDIT.md`](BOOT_CAUSAL_AUDIT.md) performed exact
image A/B/A replays: failed image A reproduced the panic, a preserved image B
reached the workload, and traced A reproduced the panic. That is evidence of
an image-sensitive trigger, not proof that filesystem layout caused it. Its
TracerV records were sparse and skipped PCs. The accepted F2 config sets
`CPUManagedAXI4Params(dataBits=512)`, the stream width is 512 bits, and the
equal-width `StreamWidthAdapter` is a direct pass-through.
`CPUManagedStreamEngine` returns/dequeues a full 512-bit queue token on each
accepted AXI read;
the low address bits do not select token lanes. In contrast, accepted
`simif_f2.cc` fills a nominal 64-byte buffer with sixteen 32-bit
`fpga_pci_peek` calls at offsets `addr+4*i`, and the SDK implementation reads
through a `uint32_t` BAR pointer. If each peek produces an independent AXI
read-response handshake, each likely consumes the next whole trace token while
only one 32-bit response is retained, dropping most token data and plausibly
explaining sparse/zero PCs. This is now a strong, source-grounded likely
collector defect, but the deployed BAR-to-PCIS transaction mapping, whether
each peek causes a distinct response handshake, and token-pop behavior have
not been measured; do not call it proven until a known-token read confirms
them.
The review was against accepted FireSim revision `b7927ea`: F2 width settings
are in `sim/midas/src/main/scala/midas/Config.scala:135-149`, stream width
selection in `CPUManagedStreamEngine.scala:30-40`, address selection and
dequeue/R-handshake in that engine's lines 219-255, the host loop in
`simif_f2.cc:231-245`, and `fpga_pci_peek` in the accepted AWS SDK's
`fpga_pci.c:384-396`. Its PCIS test
`test_peek_poke_pcis_axsize.sv:38-54` covers transfer-size encodings 0–6,
but does not prove the deployed `fpga_pci_peek` request/pop behavior.
This would corrupt trace evidence, not cause the guest's Linux panic. The trace
did not identify the first divergence.

The accepted F2 TracerV bridge is limited in what it can answer. The reviewed
`TracerVBridge.scala` (SHA-256
`302a23c5…`) emits cycle count and up to seven retired `(valid, iaddr)` slots;
it discards the instruction, `is_compressed`, exception, and branch metadata
available earlier in the Rocket trace path. It has no fetch PC, redirect,
kill/replay, or IFU parcel-selection signals. Accepted FireSim source sets the
CPU-managed AXI width to 512 bits, and the stream adapter is equal-width
pass-through. A queue read handshake consumes a full trace token; low address
bits are not lane selectors. The accepted manager's `simif_f2.cc` (SHA-256
`22e5b11f…`) loops over a 64-byte buffer as sixteen `fpga_pci_peek` operations
at 4-byte offsets, and the SDK `fpga_pci_peek` loads a `uint32_t` from the BAR
mapping. If each host peek causes an independent AXI R handshake, it reads a
different whole token rather than another lane of the same token, regardless
of whether the endpoint reports a narrow or full-width transaction. This is
the leading explanation for sparse/missing PCs, but host BAR transaction
mapping, response coalescing, and one-pop-per-peek behavior have not been
directly observed. Validate these with a known-token response before using old
trace gaps as execution evidence. Even a validated retirement trace
can identify the last committed PC and resolved next-PC sequence, but not the
fetch/redirect event that first selected `+0xa8`.

The fixed known-code TraceRV smoke now models the selector's registered
trigger edge: it starts at the preceding caller `jal`, whose PC arms capture
but is omitted, and expects the first probe instruction on the next retired
cycle. The return-site end PC is expected in the capture before disable. This
behavior was first reviewed in FireSim snapshot `b2211da3` (under Chipyard
`f503763b`). The reviewed `TracerVBridge.scala` SHA-256
`302a23c5873d1f21889e799b2578c7d6285a1db510467989b8a8881c5137db70` was then
verified identical in the accepted `b7927ea` pinned FireSim source roots on
both manager worker checkouts. This establishes file-level source identity for
the trigger implementation; it does not independently reconstruct the full
AGFI build. The contract remains a local candidate until a target trace is
collected.

Current hypotheses, in descending usefulness for testing:

1. **Fetch/redirect or instruction-length metadata mismatch:** Rocket's
   sequential next-PC path uses the decoded instruction-length bit. In the
   source snapshot pinned by the platform-discovery manifest, a 32-bit branch
   treated as compressed could advance by 2 bytes on a not-taken path and land
   at branch+2. The byte-bound debug disassembly shows a `blt` at `+0xa6`
   whose expected destinations are `+0xaa` (not taken) or `+0xe0` (taken),
   never `+0xa8`. This makes stale fetch response, redirect/replay bookkeeping,
   or wrong RVC metadata/data association falsifiable hypotheses. The saved
   `a4=0` makes this branch false if it was the dynamic predecessor, but does
   not prove that predecessor relation or record the dynamic branch result,
   decoded RVC bit, frontend request/response PC, or redirect/kill state.
   These missing signals prevent distinguishing the hypotheses.
2. **Image/rootfs/startup sensitivity:** prior A/B/A suggests some images
   trigger the event. Current worker1/worker2 startup and payload contents
   match apart from generated identity metadata, but they are separate images
   and one attempt per worker. The pair therefore does not assign the outcome
   to a worker or to run-to-run variation.
3. **Instruction memory / trace path:** fetch or memory corruption could
   produce the same PC symptom. Separately, a likely TracerV collector bug may
   discard records if each 32-bit BAR peek causes a full-token queue
   handshake. That can explain bad trace telemetry, not the guest panic
   itself. Verify BAR-to-AXI mapping, response handshakes, and token behavior
   before trusting or repairing the trace path; this remains distinct from
   runtime instruction-memory corruption.
4. **Scalar MulDiv replay:** a separate Rocket/Saturn integration issue was
   previously localized for a younger iterative multiply after vector replay.
   There is no evidence vector replay or an active MulDiv existed during this
   Linux `find` startup panic. Do not treat that as the cause without trace
   evidence.
5. **Interrupt-context accounting:** if the intended Linux panic branch ran,
   it saw `in_interrupt()==true`, which includes NMI/IRQ/softirq accounting or
   bottom-half-disabled context. Given the suspected control-flow anomaly, the
   panic text is not a direct raw-counter measurement. It does not establish
   that an interrupt caused the PC anomaly. Capture raw preempt/IRQ nesting at
   first exception entry and again at panic, plus task/IRQ-stack bounds.

An independent Rocket source review of the platform-pinned Chipyard discovery
snapshot (`Rocket 55bcad0f`, `Saturn dfe75de2`) found a concrete prediction:
Rocket's sequential next-PC uses the decoded instruction-length bit. If the
`blt` at `+0xa6` is incorrectly marked compressed, the not-taken sequential
PC would be `+0xa8`; its expected paths are `+0xaa` (not taken) or `+0xe0`
(taken). A stale-length-only explanation therefore requires the branch to
execute, be not taken, and use `RVC=true` for this 32-bit instruction. If it
was taken, the target should override the sequential increment, so a trap at
`+0xa8` would additionally require a wrong-path exception/squash failure or a
different cause. The panic record includes `a4=0`, but lacks a
committed-predecessor binding, decoded RVC bit, frontend request/response PC,
and redirect/kill state needed to distinguish these hypotheses.

The two leading pipeline hypotheses are not interchangeable. Under a stale
length-tag hypothesis, the branch at B would be accepted with 32-bit bytes but
an incorrect 16-bit metadata tag; if not taken, the resolved sequential PC
would become B+2 and the illegal packet there could trap without a squash.
Under a wrong-path exception hypothesis, an older redirect to a target other
than B+2 would have to kill a younger B+2 packet, but its exception-valid
state would survive. That explains delivery of the trap but not how B+2 was
selected; a bad prediction, parcel selection, or earlier transfer would also
be needed. A useful RTL trace must bind branch PC/raw bytes/RVC metadata,
operands and branch decision to resolved NPC/retirement, then show the fault
packet's age, exception-valid, redirect/kill, and the tuple written to SEPC,
STVAL and SCAUSE. Retired-PC-only evidence may show the same suffix for both.

The pinned Rocket implementation is available at
[`RocketCore.scala` (commit `55bcad0f`)](https://github.com/chipsalliance/rocket-chip/blob/55bcad0f59436de98ea510334121de8546b9e9d7/src/main/scala/rocket/RocketCore.scala).
It carries `ibuf.io.inst(0).bits.rvc` into `ex_reg_rvc` and `mem_reg_rvc`, then
forms the non-taken branch's sequential next PC with a 2-byte increment when
that bit is true and 4 bytes otherwise. The official
[RISC-V C-extension specification](https://docs.riscv.org/reference/isa/_attachments/riscv-unprivileged.pdf)
allows instructions to start on any 16-bit boundary, so branch+2 is a legal
PC; the question is whether this particular branch was incorrectly treated as
a 16-bit instruction. The official [RISC-V privileged specification](https://docs.riscv.org/reference/isa/v20250508/_attachments/riscv-privileged.pdf)
says a vector instruction raises illegal-instruction when VS is Off and
permits `stval` to report the faulting instruction bits; both conditions match
the saved trap fields and the accepted kernel bytes.

## Bounded next diagnostics

1. **Validate retirement-trace transport and recover committed context.** The
   accepted TracerV bridge records retired PCs/cycle counts, not fetch PCs,
   redirect/kill state, or RVC metadata. First validate raw 512-bit beats and
   reconstructed retirement PCs with a deterministic known-code trace that
   includes compressed instructions and taken/not-taken branches. If valid,
   it can show the last committed PC and perhaps the branch's resolved next
   PC, but cannot explain a wrong fetch/redirect by itself. The bound static
   kernel has
   no symbol, direct B/J target, or relocation at `kernfs_get_inode+0xa8`. Read
   the saved register dump for the branch predicate (`a4=0` means the `blt` is
   false if that branch is the predecessor). A true fetch/RVC/redirect
   diagnosis requires signals absent from the accepted TracerV bridge. Also
   capture preempt/IRQ nesting and BH-disabled state. For historical MCF
   and NAB PCs, obtain their own kernel ELF/build IDs and trap CSR mappings.
   Never infer identity from filenames alone.
2. **Use QEMU as a software control.** Boot the same base kernel/rootfs or run
   the exact `S10mdev` `find` operation under QEMU where feasible. A QEMU pass
   checks Linux/software behavior but cannot clear a Saturn execution fault.
   Preserve the exact kernel/rootfs identity if this control is attempted; the
   current task rootfs expects FireSim-specific devices, so first verify that
   QEMU can provide the required block/network devices rather than interpreting
   a device-setup failure as a kernel result. The previously generated
   standalone Verilator simulator stopped in its boot ROM and lacks the
   FireSim/Chipyard host-bridge handoff needed to launch Linux. It is therefore
   not currently a usable Linux-panic comparator; do not spend on a rebuild
   unless a bounded path to the same guest is demonstrated.
3. **If hardware diagnosis is justified, use a fresh task and change one
   factor.** The highest-information follow-up is a same-image replay on the
   alternate worker, or an exact A/B/A replay with only the image/rootfs
   variable changed, after fresh preflight. Capture full UART,
   scause/sepc/stval/sstatus, task identity, and direct PC/FireSim progress.
   If accepted-image observability permits, include fetched PC/instruction,
   instruction-length metadata, branch outcome, frontend request/response PC,
   redirect/replay, and fetch-queue kill/enqueue state.
   Do not retry the consumed DIV/REM stage. Stop if the task cannot be admitted
   or if the experiment would only repeat an identical failure without
   distinguishing a hypothesis.
4. **Do not trust another TracerV dump until the transport is validated.**
   First reconcile BAR/queue widths and read semantics with the accepted
   driver/RTL. The minimal discriminating RTL/host test should preload 512-bit
   tokens whose 32-bit words encode both token and word indices, issue the
   collector's sixteen reads at `base+4*i`, then compare AR/R handshakes,
   queue pops, and returned data against one full 64-byte read. Exercise both
   ARSIZE=2 and ARSIZE=6 if the testbench supports them, and inspect BAR
   mapping/cacheability and any coalescing. If tracing is used, first verify
   consecutive retired PCs against known code; this bridge cannot capture the
   fetch/redirect signals needed to identify the first fetch divergence.

The accepted AGFI, driver, bootbinary, base rootfs and trigger helpers remain
unchanged. No RTL fix or new FPGA image has been attempted. The current
performance experiment produced valid N=8 DIV/REM measurements on worker2;
N=256 has an incomplete matched counter-gate set and is excluded pending
analysis. Continue the cost-model research with those limitations explicit.

## December 3 worker-1 VLS-labeled guest: repeat pre-workload panic

The fresh `vls-modeaware-v2-worker1-sample002-20261203` stage used the exact
accepted image/driver/bootbinary and a newly constructed, hash-verified
generic-C rootfs. It reached Linux `/init`, mounted the rootfs, and started
`S10mdev`, then trapped at the already observed `kernfs_get_inode+0xa8` site
in PID 81 (`find`) at guest uptime 0.917293 s. Saved `sstatus` reports VS Off;
the trapped word is `0x85260207`. The exact role ELFs never ran: no runner,
probe, role, correctness, or cycle markers appeared. The manager task returned
0 after the watchdog archived UART and performed the reviewed exact-driver
cleanup; this is not workload success. Worker 1's idle postflight passed.

The sanitized machine-readable record is
[`vls-v2-worker1-sample002-boot-panic-20261203.json`](hardware_review/characterization/vls-v2-worker1-sample002-boot-panic-20261203.json).
Private raw evidence archive SHA-256 is
`3a37c7a252237c7536344f9d99b74f4d7043d764e547a92b3ab7e7935eb3e6cc`; raw
UART SHA-256 is `37d7194c6b988490e9950dd66b12fcaa1bcc012c2c441c7505810f2a28220fc7`.
The recurrence before the generic runner confirms this is a guest/kernel
startup issue independent of VLS/VLA code generation. It is another observation
of the known illegal-instruction signature, not a root-cause diagnosis. Do not
count it as a VLS correctness or performance result.

## Timeout-marker interpretation update

The s114 sample-003 diagnostic used a 60-second `/proc` monitor interval, but
that `sleep` is measured in simulated guest time. A later comparison stage
finished its manager task in 156.465 s while the captured guest uptime at panic
was only 0.917293 s. This is a coarse wall/guest ratio, not a calibrated
simulation-rate measurement, but at that pace a 60-guest-second wait would
outlast the 900-second host watchdog by a wide margin. Consequently the absence
of `SATURN_ROLE_PROGRESS` in sample 003 does not show that the role executable
failed to run or that it accumulated no CPU time. The old sample-002 S99run-only
attempts remain less informative: their images predated the first-action runner
marker, and no workload output or guest completion was captured.

The diagnostic runner now emits `SATURN_ROLE_EXEC_OK` only after the procfs
executable link resolves to the exact staged ELF, and supports progress sampling
from one simulated guest second. That confirms successful exec when observed;
it still does not prove `main`, kernel entry, completed iterations, or
correctness. For those, use a distinct short diagnostic ELF with explicit
`main`/kernel phase and work-unit/checksum markers on the guest UART. Do not
re-run the consumed s114/s2102 stages or use diagnostic runs as timing data.
