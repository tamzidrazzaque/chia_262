#!/bin/bash
# fdo_pre_make2 hook: restore the real RISC-V imagevalidate_* before the PASS2 build.
for f in imagevalidate_*.riscv; do [ -f "$f" ] && mv -f "$f" "${f%.riscv}"; done
exit 0
