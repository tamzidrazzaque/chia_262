#!/bin/bash
# spec_cfg.sh LABEL "EXTRA OPTIMIZE FLAGS" -> spec/configs/LABEL.cfg (private SPEC config; stock GCC 15.1,
# rv64gc, -mtune=rocket = stock default, ${OPT:--O3} -g + extra flags; QEMU submit for validation runs)
D=/scratch/trazzaque/SLICE/boom-research/p5-logic-factorial; L=$1; X=$2; PRE=${PRE:-}
T=/home/eecs/trazzaque/spec2017-research/toolchain/bin/riscv64-unknown-linux-gnu
cat > $D/spec/configs/$L.cfg <<CFG
%define label $L
%define build_ncpus 2
command_add_redirect = 1
flagsurl             = \$[top]/config/flags/gcc.xml
ignore_errors        = 1
iterations           = 1
label                = %{label}
line_width           = 1020
log_line_width       = 1020
makeflags            = --jobs=%{build_ncpus}
mean_anyway          = 1
output_format        = txt
preenv               = 1
reportable           = 0
strict_rundir_verify = 0
tune                 = base
intrate,fprate:
   copies           = 1
default:
   CC                      = $T-gcc $PRE -std=c99 -march=rv64gc -mabi=lp64d -static ${TUNE:--mtune=rocket}
   CXX                     = $T-g++ $PRE -march=rv64gc -mabi=lp64d -static ${TUNE:--mtune=rocket}
   FC                      = $T-gfortran $PRE -march=rv64gc -mabi=lp64d -static ${TUNE:--mtune=rocket}
   CC_VERSION_OPTION       = -v
   CXX_VERSION_OPTION      = -v
   FC_VERSION_OPTION       = -v
   sw_base_ptrsize = 64-bit
   sw_peak_ptrsize = 64-bit
   EXTRA_PORTABILITY = -DSPEC_LP64
500.perlbench_r,600.perlbench_s:
   PORTABILITY    = -DSPEC_LINUX_X64 -D_DEFAULT_SOURCE
521.wrf_r,621.wrf_s:
   CPORTABILITY  = -DSPEC_CASE_FLAG
   FPORTABILITY  = -fconvert=big-endian
502.gcc_r,602.gcc_s:
   CPORTABILITY = -U_FORTIFY_SOURCE
520.omnetpp_r,620.omnetpp_s:
   CXXPORTABILITY = -std=c++14
523.xalancbmk_r,623.xalancbmk_s:
   PORTABILITY   = -DSPEC_LINUX -Wno-template-body
526.blender_r:
   PORTABILITY   = -funsigned-char -DSPEC_LINUX
527.cam4_r,627.cam4_s:
   PORTABILITY   = -DSPEC_CASE_FLAG
default=base:
   OPTIMIZE       = ${OPT:--O3} -g $X
intrate,intspeed=base:
    EXTRA_COPTIMIZE = -fno-strict-aliasing
    LDCFLAGS        = -z muldefs
default=peak:
   basepeak = yes
default:
   submit = /home/eecs/trazzaque/spec2017-research/qemu/root/usr/bin/qemu-riscv64-static \${command}
CFG
