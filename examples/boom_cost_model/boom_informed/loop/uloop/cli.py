"""python -m uloop {validate-arch,plan,run,campaign,final,report,resume,status}"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from . import registry
from .config import ConfigError, load_arch, snapshot_arch, thaw
from .executor import make_executor
from .loop import Opts, bench_priority, run_benchmark, run_campaign, run_global


def _arch(args):
    registry.load_builtin()
    arch = load_arch(args.arch)
    registry.load_plugins(arch.plugins.get("modules", ()))
    return arch


def check_plugins(arch) -> list[str]:
    """validate-arch: every referenced plugin name must be registered (no silent fallbacks)."""
    errs = []
    for k in arch.knobs.knobs:
        if k.available and k.edit_backend not in registry.EDIT_BACKENDS:
            errs.append(f"knob {k.id}: edit backend {k.edit_backend!r} not registered")
    for e in arch.evaluators:
        if e.enabled and e.kind not in registry.EVALUATORS:
            errs.append(f"evaluator {e.id}: kind {e.kind!r} not registered")
    for slot, reg in (("base", registry.BASE_PREPARERS), ("builder", registry.BUILDERS), ("validator", registry.VALIDATORS)):
        n = arch.plugins.get(slot)
        if not n:
            errs.append(f"plugins.{slot} not set")
        elif n not in reg:
            errs.append(f"plugins.{slot}={n!r} not registered")
    for n in arch.plugins.get("analyzers", []) or []:
        if n not in registry.ANALYZERS:
            errs.append(f"analyzer {n!r} not registered")
    return errs


def cmd_validate(args) -> int:
    arch = _arch(args)
    errs = check_plugins(arch)
    n_free = sum(1 for k in arch.knobs.knobs if not k.builds_compiler)
    print(json.dumps({"arch": arch.id, "family": arch.family, "hash": arch.hash[:16], "knobs": len(arch.knobs.knobs),
                      "knobs_no_build": n_free, "evaluators": [(e.id, e.label, e.role, e.enabled) for e in arch.evaluators],
                      "benchmarks": list(arch.bench_list()), "errors": errs}, indent=1))
    return 1 if errs else 0


def cmd_plan(args) -> int:
    arch = _arch(args)
    benches = _benches(arch, args)
    est = sum(float(thaw(k.cost).get("est_minutes", 0)) for k in arch.knobs.enabled(args.mode) if k.builds_compiler)
    plan = {"arch": arch.id, "mode": args.mode, "benchmarks": benches,
            "stages": ["S0 prepare_base", "S1 apply_candidate", "S2 build_binary", "S3 validate_functional", "S4 evaluate (ladder)",
                       "S5 analyze", "S6 propose", "S7 decide", "S8 freeze", "S9 final_eval", "S10 novelty_ablate", "S11 report"],
            "ladder": [(e.id, e.role, e.label, "enabled" if e.enabled else "DISABLED") for e in arch.evaluators],
            "knobs_enabled": [(k.id, k.group, "aware" if k.is_aware else "conventional", "build" if k.builds_compiler else "free") for k in arch.knobs.enabled(args.mode)],
            "budgets": thaw(arch.budgets), "per_bench_compiler_build_minutes_upper": est,
            "has_search_evaluator": bool(arch.evaluators_by_role("search")),
            "note": None if arch.evaluators_by_role("search") else "NO search evaluator: candidates are unrankable; only prune/static evidence"}
    print(json.dumps(plan, indent=1, default=str))
    return 0


def _benches(arch, args) -> list[str]:
    if not getattr(args, "bench", None) or args.bench == ["all"]:
        return bench_priority(arch, list(arch.bench_list()))
    bad = [b for b in args.bench if b not in arch.bench_list()]
    if bad:
        raise ConfigError(f"benchmarks not in arch allowlist: {bad}")
    return list(args.bench)


def _opts(args) -> Opts:
    return Opts(run_id=args.run_id, mode=args.mode, iterations=args.iterations, per_round=args.per_round, null_n=args.null_n,
                keep_control=args.keep_control, wait_s=args.wait_s, rng_seed=args.seed, final=not args.no_final,
                novelty=not args.no_novelty, parallel_benchmarks=args.parallel,
                proposer_cfg=json.loads(args.proposer) if args.proposer else None)


def _executor(args):
    if args.executor in ("chia", "auto"):
        from .chia_compat import init_local_ray
        if init_local_ray(num_cpus=args.cpus) is False and args.executor == "chia":
            raise SystemExit("chia/ray unavailable")
    return make_executor(args.executor)


def cmd_run(args) -> int:
    arch = _arch(args)
    ex = _executor(args)
    benches = _benches(arch, args)
    root = args.run_root
    if getattr(args, "global_mode", False):
        res = {"results": {"global": run_global(arch, root, ex, _opts(args), benches)}}
    elif len(benches) == 1:
        res = {"results": {benches[0]: run_benchmark(arch, benches[0], root, ex, _opts(args))}}
    else:
        res = run_campaign(arch, benches, root, ex, _opts(args))
    print(json.dumps(res, indent=1, default=str))
    return 0


def cmd_report(args) -> int:
    arch = _arch(args)
    from .stages import report
    out = report(str(Path(args.run_root) / args.run_id), _benches(arch, args))
    print(Path(out["path"]).read_text())
    return 0


def cmd_status(args) -> int:
    root = Path(args.run_root) / args.run_id
    rows = []
    for d in sorted(p for p in root.iterdir() if p.is_dir() and (p / "state.json").exists()) if root.exists() else []:
        st = json.loads((d / "state.json").read_text())
        cands = list((d / "cands").glob("*/state.json")) if (d / "cands").exists() else []
        counts: dict[str, int] = {}
        for c in cands:
            s = json.loads(c.read_text()).get("state", "?")
            counts[s] = counts.get(s, 0) + 1
        rows.append({"bench": d.name, "phase": st.get("phase"), "winner": st.get("winner"), "anchor_ratio": (st.get("anchor") or {}).get("ratio"),
                     "cands": counts})
    print(json.dumps(rows, indent=1))
    return 0


def cmd_final(args) -> int:
    """Re-enter a run at the final stages only (no new proposals): freeze, final_eval, confirm, novelty."""
    arch = _arch(args)
    ex = _executor(args)
    o = _opts(args)
    o.iterations = 0
    o.null_n = 0
    res = {b: run_benchmark(arch, b, args.run_root, ex, o) for b in _benches(arch, args)}
    print(json.dumps(res, indent=1, default=str))
    return 0


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="uloop")
    sub = p.add_subparsers(dest="cmd", required=True)
    def common(sp, run=False):
        sp.add_argument("--arch", required=True)
        sp.add_argument("--bench", nargs="*")
        sp.add_argument("--mode", choices=["conventional", "aware"], default=None)
        sp.add_argument("--run-root", default=os.environ.get("ULOOP_RUNS", "uloop-runs"))
        sp.add_argument("--run-id", default="run0")
        if run:
            sp.add_argument("--iterations", type=int)
            sp.add_argument("--per-round", type=int)
            sp.add_argument("--null-n", type=int)
            sp.add_argument("--keep-control", action="store_true")
            sp.add_argument("--wait-s", type=float, default=120.0)
            sp.add_argument("--seed", type=int, default=0)
            sp.add_argument("--no-final", action="store_true")
            sp.add_argument("--no-novelty", action="store_true")
            sp.add_argument("--parallel", type=int, default=2)
            sp.add_argument("--proposer", help='JSON list, e.g. [{"name":"scripted","strategy":"coordinate"},{"name":"llm"}]')
            sp.add_argument("--global", dest="global_mode", action="store_true", help="one compiler against the geomean over --bench (generalized model)")
            sp.add_argument("--executor", choices=["auto", "local", "chia"], default="auto")
            sp.add_argument("--cpus", type=int, default=8)
    for name, fn, r in (("validate-arch", cmd_validate, False), ("plan", cmd_plan, False), ("run", cmd_run, True),
                        ("resume", cmd_run, True), ("campaign", cmd_run, True), ("final", cmd_final, True),
                        ("report", cmd_report, False), ("status", cmd_status, False)):
        sp = sub.add_parser(name)
        common(sp, r)
        sp.set_defaults(fn=fn)
    args = p.parse_args(argv)
    try:
        return args.fn(args)
    except ConfigError as e:
        print(f"config error: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
