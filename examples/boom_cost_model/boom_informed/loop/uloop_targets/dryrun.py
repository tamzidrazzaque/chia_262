"""Retargetability dry run: proposal -> compiler edit (S1) -> kernel build (S2) -> QEMU validate (S3) -> evaluate (S4, qemu-icount PRUNE
rung) -> static analysis (S5) on a tiny non-SPEC kernel, for ANY arch YAML. There is no per-arch branch in this file: everything
target-specific comes from archs/<name>.yaml (flags, march, tune, QEMU cpu, sources list, evaluators). Switching target = --arch.

Labels: icount [qemu-icount], output equality [qemu-functional], instruction-class deltas [static-asm]. NO cycle claim is made."""
from __future__ import annotations

import argparse
import json
import shutil
import time
from pathlib import Path

from . import cfg
from ._compat import BinaryArtifact, EvalRequest, ProposalContext
from .edit import BuildUnavailable, CompositeEditBackend, EditContext, EditError, GateError, GccBuilder
from .evaluators import QemuIcountEvaluator, StaticEvaluator
from .proposers.sources import SOURCES, generalized_model
from .util import PKG, atomic_json, atomic_write, ensure_dir, run, sha_file, sha_obj


def compile_kernel(arch, drv_prefix: str, flags: list[str], out: Path, src: Path) -> dict:
    drv = f"{drv_prefix}/bin/{arch.toolchain['triple']}-gcc"
    cp = run([drv, *flags, str(src), "-o", str(out)], timeout=300)
    return {"rc": cp.returncode, "stderr": cp.stderr[-400:], "cmd": [drv, *flags, str(src), "-o", str(out)]}


def make_sources(arch, seed: int, substitute: bool = False, validator=None):
    out = []
    dr = dict(arch.get("dryrun", {}))
    for name in arch.get("sources", ["scripted"]):
        cls = SOURCES[name]
        if name == "scripted":
            only = set(dr.get("scripted_only", [])) or None
            out.append(cls("coordinate" if only else "random", seed=seed, builds_ok=False, only=only, exclude_requires_patch=substitute, validator=validator))
        else:
            out.append(cls(seed=seed))
    return out


def run_dry(arch_name: str, out_dir: str | Path, *, candidates: int | None = None, seed: int = 7, work_tree: str | None = None) -> dict:
    arch = cfg.load_arch(arch_name)
    out = ensure_dir(out_dir)
    dr = dict(arch.get("dryrun", {}))
    n = candidates or dr.get("candidates", 4)
    kernel = dr.get("kernel", "tiny")
    src = PKG / arch.benchmarks["kernels"][kernel]["src"]
    store = ensure_dir(out / "store")
    builder = GccBuilder(arch, store / "compilers", work_tree, languages=("c",)) if work_tree else None
    ctx = EditContext(store=store, builder=builder, allow_substitute=bool(dr.get("substitute_compiler")) or not arch.gcc["prebuilt"].get("available"))
    edit = CompositeEditBackend(ctx)
    qemu = QemuIcountEvaluator(arch, out / "eval", inline=True)
    static = StaticEvaluator(arch)
    ledger: list[dict] = []
    preds = out / "predictions.jsonl"

    def build(label: str, spec, flags_extra) -> tuple[BinaryArtifact, dict]:
        gf = list(spec.receipt["gate_flags"]["flags"])
        flags = gf + list(flags_extra)
        exe = out / "bin" / f"{kernel}.{label}"
        ensure_dir(exe.parent)
        r = compile_kernel(arch, spec.receipt["driver_prefix"], flags, exe, src)
        if r["rc"] != 0:
            raise RuntimeError(f"kernel build failed: {r['stderr']}")
        return BinaryArtifact(path=str(exe), sha256=sha_file(exe), bench=kernel, compiler_id=spec.compiler_id, flags=tuple(flags)), r

    # control = stock flags on the arch baseline driver (compile with the arch's stock control flags)
    ctl_spec = edit.apply(arch, {})
    ctl_flags = [f"-march={arch.isa['march']}", f"-mabi={arch.isa['mabi']}"] + list(arch.isa["stock_control_flags"])
    if ctl_spec.receipt["gate_flags"].get("substitute"):   # keep substitution consistent (declared in the receipt)
        ctl_flags = [f for f in ctl_flags]
    ctl_exe = out / "bin" / f"{kernel}.control"
    ensure_dir(ctl_exe.parent)
    r = compile_kernel(arch, ctl_spec.receipt["driver_prefix"], ctl_flags, ctl_exe, src)
    if r["rc"] != 0:
        raise RuntimeError(r["stderr"])
    control = BinaryArtifact(path=str(ctl_exe), sha256=sha_file(ctl_exe), bench=kernel, compiler_id="stock-control", flags=tuple(ctl_flags))
    seen_sha = {control.sha256: "control"}

    # proposals from the arch's declared sources (data-driven)
    pctx = ProposalContext(arch=arch, bench=kernel, knobs=arch.knobs_list, features={}, history=[], anchor={}, budget_left={}, seen_binary_sha256=frozenset())
    props = [generalized_model(pctx)]
    lists = [s.candidates(pctx, n) for s in make_sources(arch, seed, ctx.allow_substitute, lambda a: edit.validate(arch, a))]
    for i in range(max((len(l) for l in lists), default=0)):      # round-robin over the arch's declared sources
        props += [l[i] for l in lists if i < len(l)]
    uniq, keys = [], set()
    for p in props:                      # one candidate per distinct sparse assignment
        k = sha_obj({kk: v for kk, v in sorted(p.knob_assignment.items())})
        if k not in keys:
            keys.add(k)
            uniq.append(p)
    props = uniq[: n + 1]

    for i, p in enumerate(props):
        cid = sha_obj({"a": p.knob_assignment, "arch": arch.hash}, 12)
        rec = {"cand_id": cid, "source": p.source_id, "conventional": p.conventional, "assignment": p.knob_assignment, "rationale": p.rationale}
        # pre-registration BEFORE any build: sha-pinned append-only line
        pred = {"cand_id": cid, "prediction": p.prediction, "t": time.time()}
        psha = sha_obj(pred)
        with open(preds, "a") as f:
            f.write(json.dumps({**pred, "sha256": psha}) + "\n")
        rec["prediction_sha256"] = psha
        try:
            errs = edit.validate(arch, p.knob_assignment)
            if errs:
                rec.update(status="invalid", errors=errs)
                ledger.append(rec)
                continue
            spec = edit.apply(arch, p.knob_assignment)
        except BuildUnavailable as e:
            rec.update(status="needs_compiler_build", note=str(e)[:200], est_build_minutes=7,
                       source_diff=edit.diff(arch, p.knob_assignment, store)[:1500])
            ledger.append(rec)
            continue
        except (EditError, GateError) as e:
            rec.update(status="gate_failed", errors=[str(e)[:300]])
            ledger.append(rec)
            continue
        extra = list(spec.extra_flags)
        if spec.receipt.get("substitute_compiler"):   # flags only a real patched compiler knows cannot be applied to the stock driver
            dropped = [f for f in extra if "riscv-saturn" in f or f.startswith("-fplugin")]
            extra = [f for f in extra if f not in dropped]
            rec["flags_dropped_on_substitute"] = dropped
        art, _ = build(cid, spec, extra)
        rec["compiler"] = {"compiler_id": spec.compiler_id, "tune_name_verified": spec.tune_name_verified, "flags": list(spec.extra_flags),
                           "substitute_compiler": bool(spec.receipt.get("substitute_compiler")), "builds_compiler": spec.receipt["builds_compiler"],
                           "novelty_refs": spec.receipt["novelty_refs"]}
        rec["binary"] = {"sha256": art.sha256}
        if art.sha256 in seen_sha:                                     # duplicate-ELF skip (Corey)
            rec.update(status="identical_to_control" if seen_sha[art.sha256] == "control" else "duplicate_binary", dedup_of=seen_sha[art.sha256])
            ledger.append(rec)
            continue
        seen_sha[art.sha256] = cid
        req = EvalRequest(arch_id=arch.id, bench=kernel, binary=art, control=control, split="search", input="test", execution="full", protocol="dryrun-icount-v1")
        t = qemu.submit(req)
        res = qemu.result(t)
        rec["evaluate"] = [{"label": m.label, "metric": m.metric, "value": m.value, "n": m.n} for m in res.measurements]
        try:
            rec["analysis"] = {"label": "static-asm", **static.analyze(art.path, control.path), "isa_gate": static.isa_gate(art.path)}
        except GateError as e:
            rec["analysis"] = {"isa_gate_failed": str(e)[:200]}
        func = [m for m in res.measurements if m.label == "qemu-functional"]
        rec["status"] = "evaluated" if func and func[0].value == 1.0 else "validation_failed"
        ledger.append(rec)

    summary = {"arch": arch.id, "arch_hash": arch.hash, "family": arch.family, "kernel": kernel, "tune_expected": arch.gcc["tune_name"],
               "control": {"sha256": control.sha256, "flags": list(control.flags)}, "qemu_cpu": arch.toolchain["qemu"].get("cpu", "default"),
               "substitute_compiler": ctx.allow_substitute, "candidates": ledger,
               "labels_used": sorted({m["label"] for r in ledger for m in r.get("evaluate", [])} | {"static-asm"}),
               "note": "icount is a PRUNE signal, not performance; no cycle claim; Saturn/Rocket: no hardware."}
    atomic_json(out / f"dryrun_{arch.id}.json", summary)
    return summary


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--arch", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--candidates", type=int)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--work-tree", help="prepared private GCC work tree enabling real tune-table builds")
    a = ap.parse_args(argv)
    s = run_dry(a.arch, a.out, candidates=a.candidates, seed=a.seed, work_tree=a.work_tree)
    print(f"== dry run: {s['arch']} ({s['family']}) kernel={s['kernel']} tune={s['tune_expected']} substitute_compiler={s['substitute_compiler']}")
    for r in s["candidates"]:
        ic = next((m["value"] for m in r.get("evaluate", []) if m["metric"] == "icount_ratio_vs_control"), None)
        fn = next((m["value"] for m in r.get("evaluate", []) if m["label"] == "qemu-functional"), None)
        print(f"  {r['cand_id']} {r['source']:<9} {r['status']:<22} icount/ctl={ic if ic is None else round(ic, 4)} [qemu-icount] output_ok={fn} [qemu-functional] {str(r['assignment'])[:60]}")


if __name__ == "__main__":
    main()
