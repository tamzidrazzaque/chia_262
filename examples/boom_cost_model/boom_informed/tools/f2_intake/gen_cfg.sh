#!/bin/bash
# gen_cfg.sh LABEL COMPILER_BIN_DIR [EXTRA_OPT]
# Private runcpu config with Anish's/Speckle's MegaBOOM baseline flags:
#   -O3 -static -march=rv64imafdc -mabi=lp64d; C -std=c99; intrate C -fno-strict-aliasing, -z muldefs;
#   Fortran -fopenmp -DSPEC_OPENMP (1 thread). GCC-15 portability flags only (no codegen effect).
# No SPEC material in this script; output goes to a private output_root.
set -e
L=$1; BIN=$2; EXTRA=${3:-}
: "${CFGDIR:?set CFGDIR}"
mkdir -p "$CFGDIR"
cat > "$CFGDIR/$L.cfg" <<CFG
# Private config $L (bin=$BIN extra='$EXTRA')
%ifndef %{build_ncpus}
%define build_ncpus 4
%endif
command_add_redirect = 1
flagsurl             = \$[top]/config/flags/gcc.xml
ignore_errors        = 1
iterations           = 1
label                = $L
line_width           = 1020
log_line_width       = 1020
makeflags            = --jobs=%{build_ncpus}
mean_anyway          = 1
output_format        = txt
preenv               = 1
reportable           = 0
tune                 = base
strict_rundir_verify = 0
intrate,fprate:
   copies           = 1
default:
   CC                      = $BIN/riscv64-unknown-linux-gnu-gcc  -std=c99 -march=rv64imafdc -mabi=lp64d -static
   CXX                     = $BIN/riscv64-unknown-linux-gnu-g++  -march=rv64imafdc -mabi=lp64d -static
   FC                      = $BIN/riscv64-unknown-linux-gnu-gfortran -march=rv64imafdc -mabi=lp64d -static
   CC_VERSION_OPTION       = -v
   CXX_VERSION_OPTION      = -v
   FC_VERSION_OPTION       = -v
   sw_base_ptrsize = 64-bit
   sw_peak_ptrsize = 64-bit
   EXTRA_PORTABILITY = -DSPEC_LP64
   ENV_OMP_NUM_THREADS = 1
500.perlbench_r:
   PORTABILITY    = -DSPEC_LINUX_X64 -D_DEFAULT_SOURCE
502.gcc_r:
   CPORTABILITY = -U_FORTIFY_SOURCE
520.omnetpp_r:
   CXXPORTABILITY = -std=c++14
523.xalancbmk_r:
   PORTABILITY   = -DSPEC_LINUX -Wno-template-body
548.exchange2_r:
   EXTRA_LDFLAGS = -fopenmp
# x264 input setup runs the target ldecod on the build host: run it under qemu-user.
# (make_stage.py strips this prefix from the guest commands)
525.x264_r:
   submit = /home/eecs/trazzaque/spec2017-research/qemu/root/usr/bin/qemu-riscv64-static \${command}
default=base:
   OPTIMIZE       = -O3 $EXTRA
   FOPTIMIZE      = -fopenmp -DSPEC_OPENMP
intrate=base:
    EXTRA_COPTIMIZE = -fno-strict-aliasing
    LDCFLAGS        = -z muldefs
CFG
echo "$CFGDIR/$L.cfg"
