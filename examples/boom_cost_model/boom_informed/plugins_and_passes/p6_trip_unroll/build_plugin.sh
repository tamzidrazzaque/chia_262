#!/bin/bash
Q=/scratch/trazzaque/SLICE/boom-research/p3-rtl-spec-sampling/qemu/qemu-9.2.4
cd $(dirname $0)/plugin && gcc -O2 -shared -fPIC -Wall $(pkg-config --cflags glib-2.0 2>/dev/null || echo -I/usr/include/glib-2.0 -I/usr/lib/x86_64-linux-gnu/glib-2.0/include) -I$Q/include/qemu -o libp6prof.so p6prof.c
