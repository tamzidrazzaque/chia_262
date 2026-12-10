"""Decision policy: search-split only, CI must exclude 1.0, anchor promotion, single-binary floor,
3-key confirmation, selection-bias (shuffled null) control, novelty classification. Pure functions."""
from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import Sequence

from .interfaces import Measurement
from .provenance.labels import single_label
from .provenance.store import HoldoutError
from .splits import assert_search_only


class PolicyError(ValueError):
    pass


@dataclass(frozen=True)
class Decision:
    verdict: str            # accept | reject | inconclusive | below_resolution | unrankable
    promote: bool
    ratio: float | None
    ci95: tuple[float, float] | None
    effect: float | None    # 1 - ratio (positive = faster)
    label: str
    n: int
    layout_seeds: tuple[int, ...]
    reason: str

    def to_json(self) -> dict:
        return {"verdict": self.verdict, "promote": self.promote, "ratio": self.ratio,
                "ci95": list(self.ci95) if self.ci95 else None, "effect": self.effect, "label": self.label,
                "n": self.n, "layout_seeds": list(self.layout_seeds), "reason": self.reason}


def primary(ms: Sequence[Measurement]) -> Measurement:
    """The ranking metric: a time ratio vs the control. Icount metrics are never primary."""
    c = [m for m in ms if m.metric.startswith("time_ratio")]
    if not c:
        raise PolicyError("no time_ratio measurement to decide on (icount alone may only prune)")
    if len(c) > 1:
        raise PolicyError("ambiguous: several time_ratio measurements; aggregate per label/seed first")
    return c[0]


def decide(ms: Sequence[Measurement], role: str, policy: dict, anchor_ratio: float = 1.0) -> Decision:
    if role == "prune":
        raise PolicyError("a prune-role evaluator can never rank or accept a candidate")
    assert_search_only(ms, "decide")
    label = single_label(ms)              # mixed labels raise
    m = primary(ms)
    min_effect = float(policy.get("min_effect", 0.03))
    floor = float(policy.get("single_binary_claim_floor", min_effect))
    min_seeds = int(policy.get("single_binary_min_seeds", 3))
    delta = float(policy.get("promote_delta", 0.005))
    r = m.value
    ci = m.ci95
    eff = 1.0 - r
    base = dict(ratio=r, ci95=ci, effect=eff, label=label, n=m.n, layout_seeds=m.layout_seeds)
    if ci is None:
        return Decision("inconclusive", False, reason="no confidence interval", **base)
    if ci[1] < 1.0:     # significantly faster
        if eff < floor and len(m.layout_seeds) < min_seeds:
            return Decision("below_resolution", False,
                            reason=f"effect {eff:.4f} < {floor} with {len(m.layout_seeds)} layout seeds (<{min_seeds}); no single-binary claim",
                            **base)
        promote = r < anchor_ratio * (1.0 - delta)
        return Decision("accept", promote, reason="CI excludes 1.0 (faster)" + ("" if promote else f"; not > {delta:.3%} better than anchor"), **base)
    if ci[0] > 1.0:
        return Decision("reject", False, reason="CI excludes 1.0 (slower)", **base)
    return Decision("inconclusive", False, reason="CI contains 1.0", **base)


def prune_gate(icount_ratio: float, prune_ratio: float = 1.05) -> tuple[bool, str]:
    """R1: prune only. True => discard the candidate; never used to accept or rank."""
    if icount_ratio > prune_ratio:
        return True, f"icount ratio {icount_ratio:.4f} > {prune_ratio} (qemu-icount proxy; prune only)"
    return False, "kept (icount is a proxy: not evidence of speedup)"


def three_key(search: Measurement | None, holdout: Measurement | None, final: Measurement | None) -> dict:
    """Anish-style 3-key confirmation: search, held-out same-input, and full/ref must each show the candidate
    faster (ratio < 1) and the FINAL key's CI must exclude 1.0. Labels may differ across keys but are reported."""
    keys = {"search": search, "holdout": holdout, "final": final}
    missing = [k for k, v in keys.items() if v is None]
    if missing:
        return {"confirmed": False, "reason": f"missing keys {missing}", "keys": {}}
    sign = {k: v.value < 1.0 for k, v in keys.items()}
    final_sig = final.ci95 is not None and final.ci95[1] < 1.0
    ok = all(sign.values()) and final_sig
    return {"confirmed": ok, "sign": sign, "final_ci_excludes_1": final_sig,
            "labels": {k: v.label for k, v in keys.items()},
            "reason": "all three keys faster and final CI excludes 1.0" if ok else "a key disagrees or final CI includes 1.0"}


def null_control_summary(null_ratios: Sequence[float], winner_ratio: float, n_eval: int | None = None,
                         seed: int = 0, draws: int = 4000) -> dict:
    """Selection-bias estimate: ratios from N random in-schema (shuffled/null) candidates, same pipeline.
    Reports the best null ratio, the mean best-of-N null over bootstrap draws, and the empirical p of the winner."""
    nr = sorted(null_ratios)
    if not nr:
        return {"n_null": 0, "note": "no null candidates evaluated; selection bias NOT estimated"}
    n = n_eval or len(nr)
    rng = random.Random(seed)
    boot = [min(rng.choice(nr) for _ in range(n)) for _ in range(draws)]
    p = sum(1 for b in boot if b <= winner_ratio) / draws
    return {"n_null": len(nr), "best_null_ratio": nr[0], "mean_null_ratio": sum(nr) / len(nr),
            "expected_best_of_n_null": sum(boot) / draws, "winner_ratio": winner_ratio,
            "p_null_best_of_n_at_least_as_good": p,
            "winner_beats_null_best": winner_ratio < nr[0]}


def classify_novelty(winner_ratio: float, variants: dict[str, float | None], aware_gain_floor: float = 0.5,
                     reproduce_frac: float = 0.8) -> dict:
    """variants maps a named ablation to its ratio vs stock (None = not measured). Names (by convention):
       stock_flag:<name>   existing-GCC flag control (-flto, -funroll-loops, FDO, -mtune=<existing>...)
       param_only / tune_only   decomposition of the winner's own knobs by knob.novelty_ref / group
       without_aware       winner minus its microarchitecture-aware knobs
    Gains are in log space. Status values: conventional-flag-equivalent | conventional-cost-tuning |
    uarch-aware | unclear | not-measured."""
    gw = -math.log(winner_ratio)
    if gw <= 0:
        return {"novelty_status": "not-measured", "reason": "winner has no gain", "matching_control": None}

    def frac(r):
        return None if r is None else (-math.log(r)) / gw

    fr = {k: frac(v) for k, v in variants.items()}
    flags = {k: f for k, f in fr.items() if k.startswith("stock_flag:") and f is not None}
    if flags:
        k, f = max(flags.items(), key=lambda kv: kv[1])
        if f >= reproduce_frac:
            return {"novelty_status": "conventional-flag-equivalent", "matching_control": k, "fraction_of_gain": f, "fractions": fr}
    if fr.get("param_only") is not None and fr["param_only"] >= reproduce_frac:
        # param/flag/policy-preset knobs ARE existing GCC command-line mechanisms
        return {"novelty_status": "conventional-flag-equivalent", "matching_control": "param_only", "fraction_of_gain": fr["param_only"], "fractions": fr}
    if fr.get("tune_only") is not None and fr["tune_only"] >= reproduce_frac:
        return {"novelty_status": "conventional-cost-tuning", "matching_control": "tune_only", "fraction_of_gain": fr["tune_only"], "fractions": fr}
    wa = fr.get("without_aware")
    if wa is not None:
        if wa <= 1 - aware_gain_floor:
            return {"novelty_status": "uarch-aware", "matching_control": None,
                    "fraction_of_gain_without_aware": wa, "fractions": fr}
        return {"novelty_status": "conventional-cost-tuning", "matching_control": "without_aware", "fraction_of_gain": wa, "fractions": fr}
    if not any(v is not None for v in fr.values()):
        return {"novelty_status": "not-measured", "matching_control": None, "fractions": fr}
    return {"novelty_status": "unclear", "matching_control": None, "fractions": fr}


_T95 = {1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571, 6: 2.447, 7: 2.365, 8: 2.306, 9: 2.262, 10: 2.228}


def aggregate_seeds(per_seed: Sequence[Measurement]) -> Measurement:
    """Combine per-layout-seed ratios (each paired with a same-seed control) into one Measurement.
    Value = geomean; with >=2 seeds the CI is a t-interval on log ratios (honest wide CI for 2-3 seeds);
    with 1 seed the single-binary CI is kept and layout_seeds has length 1 (no layout control)."""
    label = single_label(per_seed)
    ms = list(per_seed)
    if len({(m.metric, m.split, m.input, m.execution) for m in ms}) != 1:
        raise PolicyError("cannot aggregate seeds across metric/split/input/execution")
    logs = [math.log(m.value) for m in ms]
    k = len(ms)
    mean = sum(logs) / k
    seeds = tuple(s for m in ms for s in (m.layout_seeds or ()))
    n_tot = sum(m.n for m in ms)
    if k >= 2:
        var = sum((x - mean) ** 2 for x in logs) / (k - 1)
        t = _T95.get(k - 1, 1.96)
        half = t * math.sqrt(var / k)
        ci = (math.exp(mean - half), math.exp(mean + half))
        variance = var
    else:
        ci, variance = ms[0].ci95, ms[0].variance
    m0 = ms[0]
    return Measurement(label, m0.metric, math.exp(mean), n_tot, ci, variance, m0.split, m0.input, m0.execution,
                       seeds, m0.control_id, {"per_seed": [x.value for x in ms], "n_seeds": k})


def geomean_measurement(ms: Sequence[Measurement], metric: str = "time_ratio_geomean_vs_control") -> Measurement:
    """Global mode: geomean over benchmarks of same-label ratios. CI combines per-bench log-space SEs (independent)."""
    label = single_label(ms)
    ms = list(ms)
    if len({(m.split, m.input, m.execution) for m in ms}) != 1:
        raise PolicyError("geomean across different split/input/execution")
    logs = [math.log(m.value) for m in ms]
    ses = []
    for m in ms:
        if m.ci95 is None:
            return Measurement(label, metric, math.exp(sum(logs) / len(logs)), sum(x.n for x in ms), None, None,
                               ms[0].split, ms[0].input, ms[0].execution, (), "", {"per_bench": [x.value for x in ms]})
        ses.append((math.log(m.ci95[1]) - math.log(m.ci95[0])) / (2 * 1.96))
    mean = sum(logs) / len(logs)
    se = math.sqrt(sum(x * x for x in ses)) / len(ses)
    return Measurement(label, metric, math.exp(mean), sum(x.n for x in ms), (math.exp(mean - 1.96 * se), math.exp(mean + 1.96 * se)),
                       se * se, ms[0].split, ms[0].input, ms[0].execution, (), "", {"per_bench": [x.value for x in ms]})
