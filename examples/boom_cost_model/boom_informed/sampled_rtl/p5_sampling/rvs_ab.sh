#!/bin/bash
# rvs_ab.sh: time a NEW binary against an existing sampled reference (same program points), sampled MegaBOOM RTL.
#
#   rvs_ab.sh --group REF_GROUP.json --label NAME --exe /abs/new_binary --rundir /abs/your_run_dir --work /abs/your_workdir
#             [--sim /abs/simulator] [--simargs '+fased ...'] [--par 2] [--from 200000] [--steps profile,match,ckpt,build,run,pool]
#
# REF_GROUP.json: a group file whose reference ("ref") jobs already have plan.json, markers.json, ckpt/markers_all.txt and
#   rtl/ results (e.g. the group files listed in p5-sampling RECIPE.md).
#   The reference directories are only READ.
# --exe      the new binary (statically linked rv64gc Linux; same program and inputs as the reference).
# --rundir   YOUR copy of the benchmark run directory (inputs; the program may write outputs there).
# --work     YOUR work directory: jobs/, groups/, per-window ELFs and RTL logs go here.
# Steps: profile (QEMU full run with the reference markers, exact instruction count) -> match (map every reference
#   window start to the same program point) -> ckpt (QEMU) -> build (restore ELFs) -> run (Verilator, through the
#   FIFO in $RVS_LOCKDIR, default <work>/locks with nslots=2) -> pool (ratio new/reference with basic bootstrap CI).
# Each step skips work that already exists, so the script can be re-run to resume.
# Output label: [verilator-megaboom-rtl-sampled]; instruction counts [qemu-icount].
# Contains no SPEC material.
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
P3=/scratch/trazzaque/SLICE/boom-research/p3-rtl-spec-sampling
GROUP= LABEL= EXE= RUNDIR= WORK= SIM= SIMARGS= PAR=2 FROM=200000 STEPS=profile,match,ckpt,build,run,pool TAG=
while [ $# -gt 0 ]; do case $1 in
  --group) GROUP=$(readlink -f $2); shift 2;; --label) LABEL=$2; shift 2;; --exe) EXE=$(readlink -f $2); shift 2;;
  --rundir) RUNDIR=$(readlink -f $2); shift 2;; --work) WORK=$2; shift 2;; --sim) SIM=$2; shift 2;;
  --simargs) SIMARGS=$2; shift 2;; --par) PAR=$2; shift 2;; --from) FROM=$2; shift 2;; --steps) STEPS=$2; shift 2;;
  --tag) TAG=$2; shift 2;;
  *) echo "unknown arg $1"; exit 1;; esac; done
[ -n "$GROUP" ] && [ -n "$LABEL" ] && [ -n "$EXE" ] && [ -n "$RUNDIR" ] && [ -n "$WORK" ] || { sed -n 2,20p $0; exit 1; }
mkdir -p $WORK/jobs $WORK/groups $WORK/locks
WORK=$(readlink -f $WORK)
[ -f $WORK/locks/nslots ] || echo 2 > $WORK/locks/nslots
export RVS_QEMU=${RVS_QEMU:-$P3/qemu/qemu-9.2.4/build/qemu-riscv64}
export RVS_PLUGIN=${RVS_PLUGIN:-$HERE/qemu-plugin/librvckpt.so}
export RVS_NM=${RVS_NM:-/home/eecs/trazzaque/spec2017-research/toolchain/bin/riscv64-unknown-linux-gnu-nm}
export RVS_SPIKE_BIN=${RVS_SPIKE_BIN:-$P3/spike/bin/spike}
export RVS_LOCKDIR=${RVS_LOCKDIR:-$WORK/locks}
[ -n "$SIM" ] && export RVS_SIM=$SIM
R="python3 $HERE/rvsample.py"; GR="python3 $HERE/rvs_group.py"
G2=$WORK/groups/$(basename $GROUP .json)_$LABEL.json
# job files of the new binary (one per invocation) + a group file mapping the reference jobs (read-only) and ours
python3 - "$GROUP" "$LABEL" "$EXE" "$RUNDIR" "$WORK" "$G2" <<'EOF'
import json, os, sys
grp, label, exe, rundir, work, g2 = sys.argv[1:]
g = json.load(open(grp)); jd = g.get('jobdir', os.path.dirname(grp))
jobs = {}
for inv in g['inv']:
    rk = '%s_%s' % (inv, g['ref'])
    rj = g.get('jobs', {}).get(rk, os.path.join(jd, rk + '.json'))
    j = json.load(open(rj)); j.pop('work', None)
    old_cwd = j['cwd']
    j['name'] = '%s_%s' % (inv, label); j['exe'] = exe; j['cwd'] = rundir
    if j.get('stdin'):
        j['stdin'] = os.path.join(rundir, os.path.relpath(j['stdin'], old_cwd))
    p = os.path.join(work, 'jobs', j['name'] + '.json'); json.dump(j, open(p, 'w'), indent=1)
    jobs[rk] = rj; jobs[j['name']] = p
json.dump(dict(name=g['name'] + '_' + label, ref=g['ref'], variants=[label], inv=g['inv'], jobs=jobs), open(g2, 'w'), indent=1)
print('group file', g2)
EOF
INV=$(python3 -c "import json;print(' '.join(json.load(open('$G2'))['inv']))")
refwork() { python3 -c "import json,os;g=json.load(open('$G2'));p=g['jobs']['$1_'+g['ref']];j=json.load(open(p));print(j.get('work') or os.path.join(os.path.dirname(p),j['name']))"; }
has() { case ",$STEPS," in *",$1,"*) return 0;; esac; return 1; }
cd $WORK/jobs
for i in $INV; do
  MK=$(python3 -c "import json;print(','.join(json.load(open('$(refwork $i)/markers.json'))['markers']))")
  if has profile && [ ! -f ${i}_$LABEL/profile/markers_all.txt ]; then
    echo "[profile] $i ($MK)"; $R profile ${i}_$LABEL.json --interval 100000000 --marker $MK --mall 20000 | tee ${i}_$LABEL.profile.log
  fi
done
# reference marker log: ckpt/markers_all.txt (marker pass fused with the checkpoint pass) or, for references whose
# markers came from a profile pass, profile/markers_all.txt
REFDIR=ckpt  # rvs_group.py match falls back per invocation to profile/markers_all.txt
if has match; then $GR match $G2 --refdir $REFDIR | tee $(basename $G2 .json).match.log; fi
# GAP RULE (p5 phase 2): refuse to continue when a matched window's bracket is wider than 50M instructions
if has match && [ "${RVS_ALLOW_GAP:-0}" != 1 ]; then
  python3 - $INV <<PYEOF || exit 3
import json, sys
bad = []
for inv in sys.argv[1:]:
    p = json.load(open('%s_$LABEL/plan.json' % inv))
    bad += ['%s s%03d bracket %d' % (inv, s['id'], s['bracket_ref']) for s in p['samples'] if s.get('bracket_ref', 0) > 50000000]
if bad:
    print('GAP RULE: windows with matching bracket > 50M instructions (may be in a different sub-phase):')
    print('  ' + '\n  '.join(bad))
    print('Run code/rvs_gapfill.py on the group, re-profile with the extra markers and re-match;')
    print('or set RVS_ALLOW_GAP=1 to continue anyway.')
    sys.exit(1)
PYEOF
fi
for i in $INV; do
  if has ckpt && [ ! -d ${i}_$LABEL/ckpt ]; then echo "[ckpt] $i"; $R ckpt ${i}_$LABEL.json | tee ${i}_$LABEL.ckpt.log; fi
  if has build; then $R build ${i}_$LABEL.json > ${i}_$LABEL.build.log 2>&1; fi
done
if has run; then
  for i in $INV; do $R run ${i}_$LABEL.json --par $PAR ${TAG:+--tag $TAG} ${SIMARGS:+--simargs "$SIMARGS"} > ${i}_$LABEL.run.log 2>&1 & done
  wait
fi
CALIB=${RVS_CALIB:-/scratch/trazzaque/SLICE/boom-research/p5-sampling/results/calib_v1_A.json}
if has pool; then $GR pool $G2 --from $FROM ${TAG:+--tag $TAG} --calib $CALIB --json $WORK/$(basename $G2 .json).pool.json; fi
