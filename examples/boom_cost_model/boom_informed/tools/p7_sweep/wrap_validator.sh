#!/bin/bash
# fdo_post_make1 hook (cwd = SPEC build dir): the training-run compare step executes the RISC-V
# imagevalidate_* natively (no submit) and fails with ENOEXEC. Replace each RISC-V imagevalidate_* with a
# shell wrapper that runs the real binary under QEMU user (functional only, no plugin).
Q=/home/eecs/trazzaque/spec2017-research/qemu/root/usr/bin/qemu-riscv64-static
for f in imagevalidate_*; do
  [ -f "$f" ] || continue
  [ "$(od -An -tx1 -j18 -N2 "$f" | tr -d ' ')" = "f300" ] || continue
  mv "$f" "$f.riscv"
  printf '#!/bin/sh\nexec %s "$(dirname "$0")/%s.riscv" "$@"\n' "$Q" "$f" > "$f"; chmod +x "$f"
done
exit 0
