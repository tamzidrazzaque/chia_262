#!/bin/bash
# SPEC submit: RISC-V ELFs under QEMU user (functional only); host tools (specperl/specdiff) natively.
Q=/home/eecs/trazzaque/spec2017-research/qemu/root/usr/bin/qemu-riscv64-static
m=$(od -An -tx1 -j18 -N2 "$1" 2>/dev/null | tr -d ' ')
if [ "$m" = "f300" ]; then exec $Q "$@"; else exec "$@"; fi
