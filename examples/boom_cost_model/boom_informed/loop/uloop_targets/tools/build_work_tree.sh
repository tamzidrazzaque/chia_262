#!/bin/bash
# S0 for a BOOM/Rocket/Saturn candidate compiler: private copy of the (already patched) GCC source + fresh out-of-tree configure + full build
# of `all-gcc`. Run DETACHED (setsid nohup). Usage: build_work_tree.sh SRC_TREE WORK_ROOT TOOLCHAIN [JOBS]
# Refuses to start below 40 GB free on /scratch. Footprint ~6 GB. Resumable: re-running continues make.
set -euo pipefail
SRC=$1; ROOT=$2; TC=$3; JOBS=${4:-2}
free=$(df --output=avail -BG /scratch | tail -1 | tr -dc 0-9); [ "$free" -ge 40 ] || { echo "only ${free}G free, refusing"; exit 2; }
mkdir -p "$ROOT"; [ -d "$ROOT/src" ] || cp -a "$SRC" "$ROOT/src"
mkdir -p "$ROOT/build"; cd "$ROOT/build"
export PATH=$TC/bin:$PATH      # target binutils on PATH, else HAVE_GAS_CFI_DIRECTIVE=0 (different .eh_frame)
if [ ! -f config.status ]; then
  nice -n 15 ../src/configure --target=riscv64-unknown-linux-gnu --prefix="$ROOT/unused-install" --with-sysroot=$TC/sysroot \
    --with-pkgversion=g1b306039a --with-system-zlib --enable-shared --enable-tls --enable-languages=c,c++,fortran \
    --disable-libmudflap --disable-libssp --disable-libquadmath --disable-libsanitizer --disable-nls --disable-bootstrap \
    --disable-default-pie --disable-multilib --with-abi=lp64d --with-arch=rv64gc --with-isa-spec=20191213 \
    --with-as=$TC/bin/riscv64-unknown-linux-gnu-as --with-ld=$TC/bin/riscv64-unknown-linux-gnu-ld > configure.log 2>&1
fi
nice -n 15 make -j"$JOBS" all-gcc > make.log 2>&1
grep -q "HAVE_GAS_CFI_DIRECTIVE 1" gcc/auto-host.h && echo CFI_OK || { echo NO_CFI; exit 3; }
echo BUILD_DONE "$(date)"
