#!/bin/bash
# gen_cfg.sh LABEL COMPILER_BIN_DIR [EXTRA_OPT] [MODE]
# Private runcpu config. Flags = p4-fpga-spec p4stock (Anish/Speckle MegaBOOM baseline):
#   -O3 -static -march=rv64imafdc(=rv64gc) -mabi=lp64d; C -std=c99; intrate C -fno-strict-aliasing, -z muldefs;
#   Fortran -fopenmp -DSPEC_OPENMP (1 thread). No -g.
# p7 additions = PORTABILITY ONLY (no codegen effect on the benchmarks they name; none touches intrate):
#   510.parest_r -std=c++14 (GCC 15 ambiguous template), 521.wrf_r / 527.cam4_r -DSPEC_CASE_FLAG + wrf big-endian
#   unformatted I/O + -fallow-argument-mismatch (gfortran >= 10), 527.cam4_r C implicit-int/implicit-decl
#   downgraded from error to warning (GCC >= 14), 526.blender_r -funsigned-char -DSPEC_LINUX (SPEC's own Linux flags).
#   (Same set as p3-spec-baselines / p3-combine-anish.)
# MODE: plain (default) | fdo (PASS1 -fprofile-generate, training = TEST input under qemu-user, PASS2 -fprofile-use)
# Contains no SPEC material; output goes to a private output_root.
set -e
L=$1; BIN=$2; EXTRA=${3:-}; MODE=${4:-plain}
: "${CFGDIR:?set CFGDIR}"
mkdir -p "$CFGDIR"
P=/scratch/trazzaque/SLICE/boom-research/p7-sweep
Q=/home/eecs/trazzaque/spec2017-research/qemu/root/usr/bin/qemu-riscv64-static
cat > "$CFGDIR/$L.cfg" <<CFG
# Private config $L (bin=$BIN extra='$EXTRA' mode=$MODE)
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
510.parest_r:
   CXXPORTABILITY = -std=c++14
521.wrf_r:
   CPORTABILITY  = -DSPEC_CASE_FLAG
   FPORTABILITY  = -fconvert=big-endian -fallow-argument-mismatch
526.blender_r:
   PORTABILITY   = -funsigned-char -DSPEC_LINUX
527.cam4_r:
   PORTABILITY   = -DSPEC_CASE_FLAG
   CPORTABILITY  = -Wno-error=implicit-int -Wno-error=implicit-function-declaration
   FPORTABILITY  = -fallow-argument-mismatch
# x264 input setup runs the target ldecod on the build host: run it under qemu-user.
# (make_stage.py strips this prefix from the guest commands)
525.x264_r:
   submit = $Q \${command}
default=base:
   OPTIMIZE       = -O3 $EXTRA
   FOPTIMIZE      = -fopenmp -DSPEC_OPENMP
intrate=base:
    EXTRA_COPTIMIZE = -fno-strict-aliasing
    LDCFLAGS        = -z muldefs
CFG
if [ "$MODE" = fdo ]; then
cat >> "$CFGDIR/$L.cfg" <<CFG
# FDO: profile collected on the TEST input (train_with = test), runs measured on TRAIN.
train_with = test
default=base:
   PASS1_OPTIMIZE = -fprofile-generate -fprofile-update=single
   PASS2_OPTIMIZE = -fprofile-use -fprofile-correction -Wno-missing-profile
   fdo_run1       = $Q \$command
   fdo_post_make1 = $P/code/wrap_validator.sh
   fdo_pre_make2  = $P/code/unwrap_validator.sh
CFG
fi
echo "$CFGDIR/$L.cfg"
