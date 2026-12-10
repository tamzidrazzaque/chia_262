import math
import threading

import pytest

from uloop.interfaces import BinaryArtifact, EvalRequest, Measurement
from uloop.policy import (PolicyError, aggregate_seeds, classify_novelty, decide, geomean_measurement, null_control_summary,
                          prune_gate, three_key)
from uloop.provenance import labels
from uloop.provenance.prereg import register, validate_prediction, verify_log
from uloop.provenance.store import HoldoutError, LockHeld, PreregistrationError, RunStore


def M(v=0.9, ci=(0.88, 0.92), label="model", metric="time_ratio_vs_control", split="search", n=8, seeds=(), inp="train", ex="window-sampled"):
    return Measurement(label, metric, v, n, ci, 1e-4, split, inp, ex, seeds, "ctl")


POLICY = {"min_effect": 0.03, "promote_delta": 0.005, "single_binary_claim_floor": 0.03, "single_binary_min_seeds": 3}


# ------------------------------------------------------------------ labels
def test_closed_label_set_and_extension_needs_reason():
    with pytest.raises(labels.LabelError):
        M(label="firesim-rocket-f2")
    with pytest.raises(labels.LabelError):
        labels.extend_labels(["firesim-rocket-f2"], "")
    labels.extend_labels(["firesim-rocket-f2"], "lead approved 2026-12-06")
    try:
        assert M(label="firesim-rocket-f2").label == "firesim-rocket-f2"
    finally:
        labels.reset_extensions()
    with pytest.raises(labels.LabelError):
        M(label="firesim-rocket-f2")


def test_mixed_label_aggregation_raises():
    with pytest.raises(labels.MixedLabelError):
        labels.aggregate_geomean([M(label="model"), M(label="qemu-icount")])
    with pytest.raises(labels.MixedLabelError):
        labels.aggregate_geomean([M(metric="a"), M(metric="b")])
    assert labels.aggregate_geomean([M(0.5), M(0.5)])[1] == pytest.approx(0.5)


def test_measurement_validation():
    for bad in (dict(value=float("nan")), dict(n=0), dict(split="bogus"), dict(ci=(1.1, 0.9))):
        with pytest.raises(ValueError):
            Measurement(**{**dict(label="model", metric="m", value=1.0, n=1, ci95=None, variance=None, split="search", input="train",
                                  execution="full"), **{("ci95" if k == "ci" else k): v for k, v in bad.items()}})


def test_fmt_cell_one_label():
    s = labels.fmt_cell(M(seeds=(0, 1)))
    assert "[model]" in s and "n=8" in s and "seeds=0,1" in s


# ------------------------------------------------------------------ store / prereg
def test_atomic_put_get_and_lock(tmp_path):
    s = RunStore(tmp_path / "r")
    s.put("a/b.json", {"x": 1})
    assert s.get("a/b.json") == {"x": 1}
    assert s.get("nope.json", None) is None
    with s.lock():
        with pytest.raises(LockHeld):
            with RunStore(tmp_path / "r").lock():
                pass
    with s.lock():                       # released
        pass
    with pytest.raises(ValueError):
        s.path("../escape")


def test_concurrent_put_same_path(tmp_path):
    s = RunStore(tmp_path)
    errs = []
    def w(i):
        try:
            for _ in range(30):
                s.put("shared/x.json", {"i": i})
        except Exception as e:
            errs.append(e)
    ts = [threading.Thread(target=w, args=(i,)) for i in range(6)]
    [t.start() for t in ts]; [t.join() for t in ts]
    assert not errs


PRED = {"expected_speedup": 1.02, "mechanism": "fewer divides", "expected_insn_delta": -0.01, "risk": "icache"}


def test_prediction_pinning(tmp_path):
    s = RunStore(tmp_path)
    sha = register(s, "c1", PRED)
    assert register(s, "c1", PRED) == sha                       # idempotent
    with pytest.raises(PreregistrationError):
        s.register_prediction("c1", {**PRED, "expected_speedup": 1.5})     # immutable
    with pytest.raises(PreregistrationError):
        register(s, "c2", {"expected_speedup": 1.0})
    with pytest.raises(PreregistrationError):
        s.register_prediction("c3", {**PRED, "expected_speedup": -1})
    assert validate_prediction({**PRED, "mechanism": ""})
    assert verify_log(s) == []


def test_eval_record_requires_prediction_before_build(tmp_path):
    import time
    s = RunStore(tmp_path)
    with pytest.raises(PreregistrationError):
        s.put_eval("c1", "e", {})                                 # no build, no prediction
    s.put("cands/c1/first_build.json", {"built_at": time.time() - 100})   # built BEFORE prediction
    register(s, "c1", PRED)
    with pytest.raises(PreregistrationError):
        s.put_eval("c1", "e", {})
    register(s, "c2", PRED)
    s.put("cands/c2/first_build.json", {"built_at": time.time() + 1})
    s.put_eval("c2", "e", {"ok": 1})
    assert s.exists("cands/c2/evals/e.json")


def test_holdout_vault_open_once(tmp_path):
    s = RunStore(tmp_path)
    assert not s.holdout_opened()
    r = s.open_holdout("abc")
    assert s.open_holdout("abc") == r and s.holdout_opened()
    with pytest.raises(HoldoutError):
        s.open_holdout("different")


def test_measurement_cache(tmp_path):
    s = RunStore(tmp_path)
    assert s.cache_get("k") is None
    s.cache_put("k", {"a": 1})
    assert s.cache_get("k") == {"a": 1}


def test_request_key_is_content_addressed():
    b = lambda sha, path: BinaryArtifact(path, sha, "x", "c", ())
    r1 = EvalRequest("a", "x", b("1", "/p1"), b("2", "/c"), "search", "train", "full", "p", (0,))
    r2 = EvalRequest("a", "x", b("1", "/other/path"), b("2", "/c"), "search", "train", "full", "p", (0,))
    r3 = EvalRequest("a", "x", b("3", "/p1"), b("2", "/c"), "search", "train", "full", "p", (0,))
    assert r1.key() == r2.key() != r3.key()


# ------------------------------------------------------------------ policy
def test_decide_accept_requires_ci_below_one_and_size():
    d = decide([M(0.90, (0.88, 0.92))], "search", POLICY)
    assert d.verdict == "accept" and d.promote
    assert decide([M(0.90, (0.85, 1.01))], "search", POLICY).verdict == "inconclusive"
    assert decide([M(1.05, (1.02, 1.08))], "search", POLICY).verdict == "reject"
    assert decide([M(0.90, None)], "search", POLICY).verdict == "inconclusive"


def test_below_resolution_without_layout_seeds():
    d = decide([M(0.985, (0.98, 0.99))], "search", POLICY)
    assert d.verdict == "below_resolution" and not d.promote
    d2 = decide([M(0.985, (0.98, 0.99), seeds=(0, 1, 2))], "search", POLICY)
    assert d2.verdict == "accept"


def test_promotion_needs_delta_over_anchor():
    assert decide([M(0.90, (0.89, 0.91))], "search", POLICY, anchor_ratio=0.903).promote is False
    assert decide([M(0.90, (0.89, 0.91))], "search", POLICY, anchor_ratio=0.95).promote is True


def test_decide_refuses_prune_role_holdout_and_mixed_labels():
    with pytest.raises(PolicyError):
        decide([M()], "prune", POLICY)
    with pytest.raises(HoldoutError):
        decide([M(split="holdout")], "search", POLICY)
    with pytest.raises(labels.MixedLabelError):
        decide([M(), M(label="qemu-icount", metric="icount_ratio_vs_control")], "search", POLICY)
    with pytest.raises(PolicyError):
        decide([M(metric="icount_ratio_vs_control", label="qemu-icount")], "search", POLICY)   # icount alone cannot rank


def test_prune_gate_only_prunes():
    assert prune_gate(1.2, 1.05)[0] is True
    assert prune_gate(0.7, 1.05)[0] is False                      # a great icount ratio is NOT acceptance


def test_three_key():
    ok = three_key(M(0.9), M(0.91, split="holdout"), M(0.92, (0.9, 0.94), split="final"))
    assert ok["confirmed"]
    assert not three_key(M(0.9), M(1.01, split="holdout"), M(0.92, (0.9, 0.94), split="final"))["confirmed"]
    assert not three_key(M(0.9), M(0.9, split="holdout"), M(0.92, (0.9, 1.1), split="final"))["confirmed"]
    assert not three_key(M(0.9), None, None)["confirmed"]


def test_aggregate_seeds_widens_ci():
    ms = [M(0.90, (0.89, 0.91), seeds=(0,)), M(0.96, (0.95, 0.97), seeds=(1,)), M(0.93, (0.92, 0.94), seeds=(2,))]
    a = aggregate_seeds(ms)
    assert a.layout_seeds == (0, 1, 2) and a.n == 24
    assert a.ci95[1] - a.ci95[0] > 0.05                            # layout spread dominates the per-seed CIs
    with pytest.raises(labels.MixedLabelError):
        aggregate_seeds([M(), M(label="qemu-icount")])


def test_geomean_measurement():
    g = geomean_measurement([M(0.9), M(0.8, (0.78, 0.82))])
    assert g.value == pytest.approx(math.sqrt(0.72)) and g.ci95[0] < g.value < g.ci95[1]
    with pytest.raises(labels.MixedLabelError):
        geomean_measurement([M(), M(label="qemu-icount")])


def test_null_control_and_novelty():
    s = null_control_summary([0.99, 1.0, 0.98, 1.01, 0.97, 1.0], 0.90)
    assert s["winner_beats_null_best"] and s["p_null_best_of_n_at_least_as_good"] < 0.05
    assert null_control_summary([], 0.9)["n_null"] == 0
    assert classify_novelty(0.9, {"stock_flag:-funroll-loops": 0.905, "param_only": 0.95})["novelty_status"] == "conventional-flag-equivalent"
    assert classify_novelty(0.9, {"stock_flag:x": 1.0, "param_only": 0.99, "tune_only": 0.91})["novelty_status"] == "conventional-cost-tuning"
    assert classify_novelty(0.9, {"stock_flag:x": 1.0, "without_aware": 0.99})["novelty_status"] == "uarch-aware"
    assert classify_novelty(0.9, {"stock_flag:x": 1.0})["novelty_status"] == "unclear"
    assert classify_novelty(0.9, {"stock_flag:x": None})["novelty_status"] == "not-measured"
