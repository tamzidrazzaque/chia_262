"""Provenance gates. Each returns a small JSON-able receipt dict and raises GateError on failure."""
from __future__ import annotations

import re
from pathlib import Path

from ..util import run, sha_file


class GateError(RuntimeError):
    pass


def driver(prefix: str | Path, triple: str, lang: str = "gcc") -> str:
    p = Path(prefix) / "bin" / f"{triple}-{lang}"
    if not p.exists():
        raise GateError(f"compiler driver not found: {p}")
    return str(p)


def active_tune(drv: str, flags: list[str], expected: str, *, allow_substitute: bool = False) -> dict:
    """Corey's trap: the tune that is ACTUALLY active must equal the arch tune (compile -Q --help=target with the
    exact flags). Returns tune_name_verified; substitute=True only when the caller declared a substitute compiler."""
    cp = run([drv, *flags, "-Q", "--help=target"], timeout=60)
    if cp.returncode != 0:
        raise GateError(f"driver rejected flags {flags}: {cp.stderr[-400:]}")
    m = re.search(r"^\s+-mtune=PROCESSOR\s+(\S+)", cp.stdout, re.M)
    if not m:
        raise GateError("could not read active -mtune from --help=target")
    actual = m.group(1)
    rec = {"tune_name_verified": actual, "expected": expected, "flags": flags, "substitute": False}
    if actual != expected:
        if allow_substitute:
            rec["substitute"] = True
            return rec
        raise GateError(f"active tune {actual!r} != expected {expected!r} (flags {flags})")
    return rec


def tune_known(drv: str, tune: str) -> bool:
    cp = run([drv, f"-mtune={tune}", "-x", "c", "-fsyntax-only", "/dev/null"], timeout=60)
    return cp.returncode == 0


def march_matches(drv: str, flags: list[str], march: str) -> dict:
    cp = run([drv, *flags, "-Q", "--help=target"], timeout=60)
    m = re.search(r"^\s+-march=\s+(\S+)", cp.stdout, re.M)
    return {"march_effective": m.group(1) if m else None, "requested": march}


def options_accepted(drv: str, flags: list[str]) -> dict:
    """Every flag/param of a candidate must be accepted by the actual compiler (typos otherwise become silent warnings)."""
    cp = run([drv, *flags, "-x", "c", "-fsyntax-only", "/dev/null"], timeout=60)
    ok = cp.returncode == 0 and "unrecognized" not in cp.stderr and "ignoring" not in cp.stderr.lower()
    if not ok:
        raise GateError(f"compiler rejects flags {flags}: {cp.stderr[-400:]}")
    return {"flags_accepted": True}


def unmodified_rebuild(candidate_frontends: str | Path, baseline_frontends: str | Path,
                       names=("cc1", "cc1plus", "f951")) -> dict:
    """Byte-identity of an UNMODIFIED rebuild against the baseline frontends (Anish check_unmodified_rebuild)."""
    rec = {}
    for n in names:
        a, b = Path(candidate_frontends) / n, Path(baseline_frontends) / n
        if a.exists() and b.exists():
            rec[n] = {"candidate": sha_file(a), "baseline": sha_file(b), "identical": sha_file(a) == sha_file(b)}
    if not rec:
        raise GateError("no comparable frontends")
    rec["all_identical"] = all(v["identical"] for v in rec.values())
    return rec


def forbidden_insns(objdump: str, elf: str, forbidden: list[str], required: list[str] = ()) -> dict:
    """Static ISA check on the produced binary: vector / bitmanip instruction classes by mnemonic."""
    pats = {
        "vector": re.compile(r"^\s*[0-9a-f]+:\s+[0-9a-f]+\s+(v[a-z][a-z0-9_.]*|vsetvli|vsetivli)\b", re.M),
        "bitmanip": re.compile(r"^\s*[0-9a-f]+:\s+[0-9a-f]+\s+(sh[123]add(?:\.uw)?|andn|orn|xnor|clz|ctz|cpop|min|max|minu|maxu|rol|ror|rori|bext|bset|bclr|binv|zext\.h|sext\.[bh]|rev8|orc\.b|add\.uw|slli\.uw)\b", re.M),
    }
    cp = run([objdump, "-d", elf], timeout=300)
    if cp.returncode != 0:
        raise GateError("objdump failed: " + cp.stderr[-300:])
    counts = {k: len(p.findall(cp.stdout)) for k, p in pats.items()}
    bad = {c: counts.get(c, 0) for c in forbidden if counts.get(c, 0)}
    missing = [c for c in required if not counts.get(c, 0)]
    rec = {"insn_class_counts": counts, "forbidden_hits": bad, "required_missing": missing}
    if bad:
        raise GateError(f"forbidden instruction classes present: {bad}")
    if missing:
        rec["warning"] = f"required classes absent: {missing}"
    return rec
