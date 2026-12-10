"""static [static-asm]: objdump instruction-class histogram + hot-function instruction counts for S5 analysis, and the
ISA/forbidden-class gate (vector on BOOM/Rocket; bitmanip where the FPGA image lacks Zba/Zbb)."""
from __future__ import annotations

import collections
import re
from pathlib import Path

from ..edit import gates
from ..util import run

_INSN = re.compile(r"^\s*[0-9a-f]+:\s+(?:[0-9a-f]{4,8}\s+)?([a-z][a-z0-9_.]*)\b", re.M)
_CLASS = [("div", re.compile(r"^(div|divu|divw|divuw|rem|remu|remw|remuw)$")), ("mul", re.compile(r"^(mul|mulh|mulhsu|mulhu|mulw)$")),
          ("fdiv", re.compile(r"^f(div|sqrt)\.")), ("branch", re.compile(r"^(beq|bne|blt|bge|bltu|bgeu|beqz|bnez|bltz|bgez|blez|bgtz|bgt|ble|bgtu|bleu)$")),
          ("load", re.compile(r"^(l[bhwd]u?|fl[wd]|c\.[lf]*[wd]*sp|c\.l[wd]|c\.fl[wd])$")), ("store", re.compile(r"^(s[bhwd]|fs[wd]|c\.s[wd]|c\.fs[wd])")),
          ("vector", re.compile(r"^v[a-z]")), ("cmov_like", re.compile(r"^(czero\.eqz|czero\.nez)$"))]


def histogram(objdump: str, elf: str) -> dict:
    cp = run([objdump, "-d", elf], timeout=600)
    if cp.returncode != 0:
        raise RuntimeError(cp.stderr[-300:])
    ops = _INSN.findall(cp.stdout)
    cls = collections.Counter()
    for o in ops:
        for name, rx in _CLASS:
            if rx.match(o):
                cls[name] += 1
        cls["total"] += 1
    return {"label": "static-asm", "classes": dict(cls), "top_ops": collections.Counter(ops).most_common(12)}


def diff_hist(a: dict, b: dict) -> dict:
    keys = set(a["classes"]) | set(b["classes"])
    return {k: b["classes"].get(k, 0) - a["classes"].get(k, 0) for k in sorted(keys)}


class StaticEvaluator:
    kind = "static"
    label = "static-asm"

    def __init__(self, arch):
        self.arch = arch
        self.objdump = f"{arch.toolchain['bin_dir']}/{arch.toolchain['triple']}-objdump"

    def capabilities(self) -> dict:
        return {"executes": False, "label": self.label, "roles": ["analysis", "gate"]}

    def prepare(self, arch, bench, stock):
        return {}

    def analyze(self, cand_elf: str, control_elf: str) -> dict:
        a, b = histogram(self.objdump, control_elf), histogram(self.objdump, cand_elf)
        return {"label": self.label, "control": a["classes"], "candidate": b["classes"], "delta": diff_hist(a, b)}

    def isa_gate(self, elf: str) -> dict:
        iso = self.arch.isa
        return gates.forbidden_insns(self.objdump, elf, list(iso.get("forbidden", {}).get("insn_classes", [])),
                                     list(iso.get("required", {}).get("insn_classes", [])))

    def submit(self, req):
        raise RuntimeError("static is synchronous: use analyze()/isa_gate()")

    def poll(self, t):
        return "DONE"

    def result(self, t):
        raise RuntimeError("static is synchronous")
