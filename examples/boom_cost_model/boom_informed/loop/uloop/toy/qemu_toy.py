"""Toy riscv plugins that run on this host's cross toolchain + QEMU-user: base preparer, flag edit backend, C builder,
QEMU validator, objdump analyzer. The toy kernel is not SPEC. Real targets provide their own plugins."""
from __future__ import annotations

import collections
import hashlib
import os
import re
import subprocess
from pathlib import Path

from .. import registry
from ..config import thaw
from ..gates import GateError, active_tune
from ..interfaces import BinaryArtifact, CompilerSpec
from ..provenance.hashing import sha_file, sha_obj

PKG = Path(__file__).resolve().parent.parent


def _driver(arch) -> str:
    d = (arch.gcc.get("prebuilt") or {}).get("driver")
    if not d or not os.path.exists(d):
        raise FileNotFoundError(f"arch.gcc.prebuilt.driver missing: {d}")
    return d


def _flags(arch, spec: CompilerSpec) -> list[str]:
    return list(arch.isa["base_flags"]) + list(spec.extra_flags)


def qemu_cmd(arch) -> list[str]:
    q = (arch.validation.get("qemu") or {})
    return [q.get("binary", "qemu-riscv64")]


class ToyBase:
    name = "toy_base"

    def prepare(self, arch, run_dir):
        d = _driver(arch)
        tune = active_tune(d, list(arch.isa["base_flags"]), arch.gcc.get("tune_name", ""))
        ver = subprocess.run([d, "--version"], capture_output=True, text=True).stdout.splitlines()[0]
        dsha = sha_file(d)
        spec = CompilerSpec(dsha[:16], None, (), tune, {"driver": d, "version": ver, "driver_sha256": dsha})
        return {"gcc_id": sha_obj({"v": ver, "d": dsha})[:16], "stock": spec.to_json(), "version": ver}


class ToyFlagsEdit:
    """Flags-only backend (cost 0 builds). edit_args: {flag: "-funroll-loops"} for bools, {template: "-mbranch-cost={v}"}."""
    name = "toy_flags"

    def validate(self, arch, assignment):
        errs = []
        ids = arch.knobs.by_id()
        for k in assignment:
            a = thaw(ids[k].edit_args)
            if "flag" not in a and "template" not in a:
                errs.append(f"{k}: edit_args needs flag or template")
        return errs

    def flags(self, arch, assignment) -> list[str]:
        ids = arch.knobs.by_id()
        out = []
        for k, v in sorted(assignment.items()):
            a = thaw(ids[k].edit_args)
            v = thaw(v)
            if "template" in a:
                out.append(a["template"].format(v=v))
            elif v is True or (isinstance(v, str) and v):
                out.append(a["flag"] if v is True else a["flag"].format(v=v))
        return out

    def apply(self, arch, assignment):
        fl = self.flags(arch, assignment)
        d = _driver(arch)
        tune = active_tune(d, list(arch.isa["base_flags"]) + fl, arch.gcc.get("tune_name", ""))   # gate: tune still active
        return CompilerSpec(sha_obj({"f": fl, "d": sha_file(d)})[:16], None, tuple(fl), tune, {"backend": self.name})


class ToyCBuilder:
    name = "toy_c"
    supports_layout_seed = True

    def build(self, arch, bench, spec, layout_seed, out_dir):
        contract = thaw(arch.benchmarks["per_bench_contract"][bench])
        src = str((PKG / contract["source"]).resolve()) if not os.path.isabs(contract["source"]) else contract["source"]
        out = str(Path(out_dir) / f"{bench}.s{layout_seed}.elf")
        cmd = [_driver(arch), *_flags(arch, spec), f"-DLAYOUT_PAD={layout_seed * 16}", src, "-o", out]
        p = subprocess.run(cmd, capture_output=True, text=True)
        if p.returncode:
            raise RuntimeError(f"compile failed: {p.stderr[:300]}")
        return BinaryArtifact(out, sha_file(out), bench, spec.compiler_id, tuple(_flags(arch, spec)), layout_seed)


class ToyQemuValidator:
    name = "toy_qemu"

    def validate(self, arch, binary, oracle):
        p = subprocess.run([*qemu_cmd(arch), binary.path], capture_output=True, timeout=int(arch.validation.get("timeout", 120)))
        md5 = hashlib.md5(p.stdout).hexdigest()
        want = oracle.get("expected_stdout_md5")
        checks = {"exit_zero": p.returncode == 0, "stdout_md5": (want is None) or md5 == want}
        forb = thaw((arch.isa.get("forbidden") or {}).get("insn_regex"))
        if forb:
            funcs = oracle.get("hot_functions") or ["main"]      # static libc may legitimately contain ifunc variants
            od = "".join(subprocess.run([arch.isa.get("objdump", "riscv64-unknown-linux-gnu-objdump"), f"--disassemble={f}", binary.path],
                                        capture_output=True, text=True).stdout for f in funcs)
            checks["no_forbidden_insn"] = re.search(forb, od) is None
        return {"ok": all(checks.values()), "label": "qemu-functional", "checks": checks, "stdout_md5": md5}


class StaticAsmCore:
    """Instruction-mix delta of the hot function(s) vs control via objdump [static-asm]."""
    name = "static_asm_core"

    def _hist(self, arch, path, funcs):
        od = arch.isa.get("objdump", "riscv64-unknown-linux-gnu-objdump")
        h: collections.Counter = collections.Counter()
        for f in funcs:
            txt = subprocess.run([od, "-d", f"--disassemble={f}", path], capture_output=True, text=True).stdout
            for line in txt.splitlines():
                m = re.match(r"\s+[0-9a-f]+:\s+[0-9a-f]+\s+(\S+)", line)
                if m:
                    h[m.group(1)] += 1
        return h

    def analyze(self, arch, bench, binary, control, results):
        contract = thaw(arch.benchmarks["per_bench_contract"].get(bench, {})) if arch.benchmarks.get("per_bench_contract") else {}
        funcs = contract.get("hot_functions", ["main"])
        hb, hc = self._hist(arch, binary.path, funcs), self._hist(arch, control.path, funcs)
        delta = {k: hb[k] - hc[k] for k in set(hb) | set(hc) if hb[k] != hc[k]}
        top = sorted(delta.items(), key=lambda kv: -abs(kv[1]))[:6]
        return {"features": {"hot_functions": funcs, "insn_total": sum(hb.values()), "insn_total_control": sum(hc.values()),
                             "mnemonic_delta": dict(top),
                             "generated_instructions": f"{sum(hb.values())} vs {sum(hc.values())} static insns in {funcs}; top deltas {dict(top)}"},
                "label": "static-asm"}


def register():
    registry.BASE_PREPARERS.register("toy_base", ToyBase)
    registry.EDIT_BACKENDS.register("toy_flags", ToyFlagsEdit)
    registry.BUILDERS.register("toy_c", ToyCBuilder)
    registry.VALIDATORS.register("toy_qemu", ToyQemuValidator)
    registry.ANALYZERS.register("static_asm_core", StaticAsmCore)
