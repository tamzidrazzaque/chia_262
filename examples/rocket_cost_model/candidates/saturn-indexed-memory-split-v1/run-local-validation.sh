#!/usr/bin/env bash
set -euo pipefail
if [[ $# -ne 4 ]]; then
  echo "usage: $0 SPLIT_NEUTRAL_CC V3_XGCC SPLIT_SETUP1_XGCC OUTPUT_DIR" >&2
  exit 2
fi
split0=$1
v3=$2
split1=$3
out=$4
qemu=${QEMU_RISCV64:?set QEMU_RISCV64 to the accepted qemu-riscv64-static binary}
sysroot=${RISCV_SYSROOT:?set RISCV_SYSROOT to the matching RV64 sysroot}
riscvcc=${RISCV_CC:?set RISCV_CC to the matching RV64 link driver}
qemu_cpu=${QEMU_CPU:-rv64,v=true,vlen=256,elen=64,vext_spec=v1.0,zvbb=true}
[[ -x "$qemu" ]] || { echo "missing executable QEMU: $qemu" >&2; exit 1; }
[[ -d "$sysroot" ]] || { echo "missing RISC-V sysroot: $sysroot" >&2; exit 1; }
[[ -x "$riscvcc" ]] || { echo "missing RISC-V linker driver: $riscvcc" >&2; exit 1; }
mkdir -p "$out"
chmod 700 "$out"
probe="$(dirname "$0")/indexed-memory-split-probe.c"
flags=(-O3 -march=rv64gcv_zvbb -mabi=lp64d -mrvv-vector-bits=scalable)
cc_args() { if [[ $(basename "$1") == xgcc ]]; then printf '%s\n' "-B$(dirname "$1")"; fi; }
mapfile -t v3_args < <(cc_args "$v3")
mapfile -t split1_args < <(cc_args "$split1")
"$split0" "${flags[@]}" -mtune=saturn-refv256d128 -S \
  -fdump-tree-vect-details="$out/split0.vect" -o "$out/split0.s" "$probe"
"$v3" "${v3_args[@]}" "${flags[@]}" -mtune=saturn-refv256d128 -S \
  -fdump-tree-vect-details="$out/v3.vect" -o "$out/v3.s" "$probe"
sed '/^[[:space:]]*\.ident[[:space:]]/d' "$out/split0.s" > "$out/split0.normalized.s"
sed '/^[[:space:]]*\.ident[[:space:]]/d' "$out/v3.s" > "$out/v3.normalized.s"
cmp "$out/split0.normalized.s" "$out/v3.normalized.s"
"$split1" "${split1_args[@]}" "${flags[@]}" -mtune=saturn-refv256d128 -S \
  -fdump-tree-vect-details="$out/split1.vect" -o "$out/split1.s" "$probe"
"$split0" "${flags[@]}" -mtune=rocket -S \
  -fdump-tree-vect-details="$out/split0-rocket.vect" -o "$out/split0-rocket.s" "$probe"
"$v3" "${v3_args[@]}" "${flags[@]}" -mtune=rocket -S \
  -fdump-tree-vect-details="$out/v3-rocket.vect" -o "$out/v3-rocket.s" "$probe"
"$split1" "${split1_args[@]}" "${flags[@]}" -mtune=rocket -S \
  -fdump-tree-vect-details="$out/split1-rocket.vect" -o "$out/split1-rocket.s" "$probe"
sed '/^[[:space:]]*\.ident[[:space:]]/d' "$out/split0-rocket.s" > "$out/split0-rocket.normalized.s"
sed '/^[[:space:]]*\.ident[[:space:]]/d' "$out/v3-rocket.s" > "$out/v3-rocket.normalized.s"
cmp "$out/split0-rocket.normalized.s" "$out/v3-rocket.normalized.s"
sed '/^[[:space:]]*\.ident[[:space:]]/d' "$out/split1-rocket.s" > "$out/split1-rocket.normalized.s"
cmp "$out/split1-rocket.normalized.s" "$out/v3-rocket.normalized.s"
for dump in "$out/split0-rocket.vect" "$out/split1-rocket.vect"; do
  if rg -q 'vector_indexed_(setup|request)_' "$dump"; then
    echo "unexpected split cost category in ordinary Rocket tune ($dump)" >&2; exit 1
  fi
done
for k in vector_indexed_setup_load vector_indexed_request_load vector_indexed_setup_store vector_indexed_request_store; do
  rg -q "$k" "$out/split0.vect" || { echo "missing $k" >&2; exit 1; }
done
python3 - "$out" <<'PY'
import re,sys
from pathlib import Path
out=Path(sys.argv[1])
def totals(path):
    text=Path(path).read_text(errors='replace')
    current='(prelude)'; result={}
    for line in text.splitlines():
        m=re.match(r'^;; Function ([^( ]+)',line)
        if m: current=m.group(1); result.setdefault(current,0); continue
        m=re.search(r' costs (\d+) in (?:prologue|body|epilogue)',line)
        if m: result[current]=result.get(current,0)+int(m.group(1))
    return result
def asm_functions(path):
    text=Path(path).read_text(errors='replace'); result={}
    for m in re.finditer(r'(?m)^([A-Za-z_][A-Za-z0-9_]*):\n',text):
        name=m.group(1)
        end=re.search(r'(?m)^\s*\.size\s+'+re.escape(name)+r'\b',text[m.end():])
        stop=m.end()+end.start() if end else len(text)
        result[name]=text[m.start():stop]
    return result
v3=totals(out/'v3.vect'); zero=totals(out/'split0.vect')
if v3 != zero: raise SystemExit(f'coefficient-0 totals differ from V3: {v3} != {zero}')
one=totals(out/'split1.vect')
changed={n for n in set(zero)|set(one) if zero.get(n,0)!=one.get(n,0)}
allowed={'indexed_load','indexed_store','indexed_masked_load'}
if not changed or not changed.issubset(allowed):
    raise SystemExit(f'coefficient-1 changed unexpected functions: {sorted(changed)}')
print('V3 and split coefficient-0 costs match per function; assembly matches after removing only .ident build metadata.')
print('Coefficient-1 cost changes are limited to:',sorted(changed))
def function_dump(path,name):
    text=Path(path).read_text(errors='replace')
    m=re.search(r'^;; Function '+re.escape(name)+r'\b',text,re.M)
    if not m: raise SystemExit(f'missing function dump: {name}')
    e=re.search(r'^;; Function ',text[m.end():],re.M)
    return text[m.start():m.end()+(e.start() if e else len(text))]
def cost_rows(path,name,kind):
    block=function_dump(path,name)
    pattern=r' (\d+) times '+re.escape(kind)+r' costs (\d+) in body'
    return [(int(a),int(b)) for a,b in re.findall(pattern,block)]
for name,old_kind,new_kind in (
    ('indexed_load','vector_gather_load','vector_indexed_request_load'),
    ('indexed_store','vector_scatter_store','vector_indexed_request_store'),
    ('indexed_masked_load','vector_gather_load','vector_indexed_request_load')):
    reference=cost_rows(out/'v3.vect',name,old_kind)
    requests=cost_rows(out/'split0.vect',name,new_kind)
    setups=cost_rows(out/'split0.vect',name,new_kind.replace('request','setup'))
    if not reference or requests != reference:
        raise SystemExit(f'{name}: request counts do not match V3 lane counts: {requests} vs {reference}')
    if len(setups) != len(requests) or any(n != 1 for n,_ in setups):
        raise SystemExit(f'{name}: setup count must be exactly one per native indexed op: {setups}')
    setups1=cost_rows(out/'split1.vect',name,new_kind.replace('request','setup'))
    if len(setups1) != len(requests) or any(n != 1 or cost != 1 for n,cost in setups1):
        raise SystemExit(f'{name}: setup=1 records must be count=1/cost=1: {setups1}')
for dump in (out/'split0.vect',out/'split1.vect'):
    for name in ('strided_load','segment_pair_load','segment_pair_store'):
        if 'vector_indexed_' in function_dump(dump,name):
            raise SystemExit(f'unexpected indexed category in {name} ({dump.name})')
for name in ('indexed_load','indexed_store','indexed_masked_load'):
    if 'vector_indexed_' not in function_dump(out/'split0.vect',name):
        raise SystemExit(f'missing indexed cost category in {name}')
asm0=asm_functions(out/'split0.s'); asm1=asm_functions(out/'split1.s')
for n in ('strided_load','segment_pair_load','segment_pair_store','main'):
    if asm0.get(n)!=asm1.get(n): raise SystemExit(f'sensitivity changed non-indexed assembly: {n}')
asm=Path(out/'split0.s').read_text(errors='replace')
for op in ('vluxei64.v','vsuxei64.v','vluxei64.v','vlse32.v','vlseg2e32.v','vsseg2e32.v'):
    if op not in asm: raise SystemExit(f'missing expected lowering opcode: {op}')
# Verify the actual segment pair functions lower through segment operations.
for name,op in (('segment_pair_load','vlseg2e32.v'),('segment_pair_store','vsseg2e32.v')):
    if op not in asm0.get(name,''): raise SystemExit(f'{name} did not lower to {op}')
PY
for variant in split0 split1; do
  cc_var=$split0; cc_args_for_var=(); if [[ "$variant" == split1 ]]; then cc_var=$split1; cc_args_for_var=("${split1_args[@]}"); fi
  "$cc_var" "${cc_args_for_var[@]}" "${flags[@]}" -mtune=saturn-refv256d128 -c \
    -o "$out/$variant.correctness.o" "$probe"
  "$riscvcc" --sysroot="$sysroot" -march=rv64gcv_zvbb -mabi=lp64d \
    -o "$out/$variant.correctness" "$out/$variant.correctness.o"
  if "$qemu" -cpu "$qemu_cpu" -L "$sysroot" "$out/$variant.correctness"; then
    echo "$variant QEMU correctness exit_status=0"
  else
    rc=$?
    echo "$variant QEMU correctness exit_status=$rc" >&2
    exit "$rc"
  fi
done
sha256sum "$probe" "$split0" "$v3" "$split1" \
  "$out/split0.s" "$out/v3.s" "$out/split1.s" \
  "$out/split0.vect" "$out/v3.vect" "$out/split1.vect" \
  "$out/split0-rocket.vect" "$out/split1-rocket.vect" "$out/v3-rocket.vect" \
  "$out/split0.correctness.o" "$out/split0.correctness" \
  "$out/split1.correctness.o" "$out/split1.correctness"
