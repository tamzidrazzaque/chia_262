import json
import os
import random
from pathlib import Path

import pytest
import yaml

from uloop import registry
from uloop.candidates import make_cand_id, neighbors, normalize
from uloop.config import (ConfigChanged, ConfigError, KnobSpace, arch_from_snapshot, eval_constraint, load_arch, load_knobs, snapshot_arch,
                          thaw)
from uloop.interfaces import ProposalContext
from uloop.proposers.composite import CompositeProposer, build_proposer
from uloop.proposers.llm import LLMProposer, LLMUnavailable, extract_json
from uloop.proposers.scripted import ScriptedProposer
from uloop.splits import (assert_search_only, default_final_plan, invocation_split, layout_seeds, strip_holdout, window_indices)

from conftest import write_variant


# ------------------------------------------------------------------ config
def test_fake_arch_loads_and_is_frozen(fake_arch):
    assert fake_arch.id == "fake" and fake_arch.hash and len(fake_arch.knobs.knobs) == 6
    with pytest.raises(TypeError):
        fake_arch.gcc["tune_name"] = "x"
    import pickle
    assert pickle.loads(pickle.dumps(fake_arch)).hash == fake_arch.hash      # ships to Ray workers


def test_unknown_top_level_key_rejected(tmp_path):
    p = write_variant(tmp_path, "bad", {"surprise": 1})
    with pytest.raises(ConfigError, match="surprise"):
        load_arch(p)


def test_label_outside_closed_set_rejected_unless_disabled(tmp_path):
    ev = [{"id": "x", "kind": "fake", "label": "firesim-saturn-f2", "role": "final"}]
    with pytest.raises(ConfigError, match="closed label set"):
        load_arch(write_variant(tmp_path, "l1", {"evaluators": [{"id": "s", "kind": "fake", "label": "model", "role": "search"}] + ev}))
    ev[0]["enabled"] = False
    a = load_arch(write_variant(tmp_path, "l2", {"evaluators": [{"id": "s", "kind": "fake", "label": "model", "role": "search"}] + ev}))
    assert [e.id for e in a.evaluators if e.enabled] == ["s"]


def test_extends_include_and_path_substitution(tmp_path):
    (tmp_path / "k.yaml").write_text(yaml.safe_dump({"schema": "uloop.knobs/1", "knobs": [
        {"id": "a", "group": "param", "type": "int", "range": [0, 5], "default": 1, "edit_backend": "fake_flags"}]}))
    (tmp_path / "k2.yaml").write_text(yaml.safe_dump({"knobs": [
        {"id": "b", "group": "flag", "type": "bool", "default": False, "edit_backend": "fake_flags"}], "constraints": ["a >= 0"]}))
    p = write_variant(tmp_path, "inc", {"paths": {"d": str(tmp_path)}, "knobs": {"include": ["${d}/k.yaml", "k2.yaml"]}})
    a = load_arch(p)
    assert [k.id for k in a.knobs.knobs] == ["a", "b"]
    assert a.knobs.constraints == ("a >= 0",)


def test_target_side_compat_surface(tmp_path):
    p = write_variant(tmp_path, "compat", {"toolchain": {"bin_dir": "/x"}, "policy": {"min_effect": "0.03_single_binary", "promote_delta": 0.005}})
    a = load_arch(p)
    assert a.toolchain["bin_dir"] == "/x" and a.policy["min_effect"] == 0.03
    assert a.knob("int_div")["group"] == "tune_field" and a.knobs.get("knobs")
    assert a.evaluator_cfg("fake")["role"] == "search"


def test_knob_validation_ranges_pairs_constraints():
    ks = load_knobs({"knobs": [
        {"id": "x", "group": "tune_field", "type": "int", "range": [1, 10], "default": [3, 5], "shape": "pair", "edit_backend": "e"},
        {"id": "m", "group": "flag", "type": "enum", "choices": ["a", "b"], "default": "a", "edit_backend": "e"}],
        "constraints": ["x.single <= x.double"]})
    assert ks.validate_assignment({"x": [3, 5]}) == []
    assert any("outside range" in e for e in ks.validate_assignment({"x": [3, 11]}))
    assert any("constraint violated" in e for e in ks.validate_assignment({"x": [6, 5]}))
    assert any("not in choices" in e for e in ks.validate_assignment({"m": "c"}))
    assert any("unknown knob" in e for e in ks.validate_assignment({"zz": 1}))
    assert any("expected pair" in e for e in ks.validate_assignment({"x": 4}))
    with pytest.raises(ConfigError, match="quote"):
        load_knobs({"knobs": [{"id": "m", "group": "flag", "type": "enum", "choices": [False, True], "default": False, "edit_backend": "e"}]})


def test_constraint_evaluator_is_safe():
    assert eval_constraint("a + 1 > b and not c", {"a": 2, "b": 2, "c": False})
    for evil in ("__import__('os').system('true')", "open('x')", "a.__class__"):
        with pytest.raises(Exception):
            eval_constraint(evil, {"a": 1})


def test_mode_filter_by_aware_flag(fake_arch):
    conv = {k.id for k in fake_arch.knobs.enabled("conventional")}
    aware = {k.id for k in fake_arch.knobs.enabled("aware")}
    assert "div_plugin" in aware and "div_plugin" not in conv and "int_div" in conv
    assert fake_arch.knobs.validate_assignment({"div_plugin": "on"}, "conventional")


def test_snapshot_and_resume_hash_refusal(tmp_path, fake_arch):
    p = snapshot_arch(fake_arch, tmp_path / "run")
    assert arch_from_snapshot(p).hash == fake_arch.hash
    snapshot_arch(fake_arch, tmp_path / "run")                                   # same config: fine
    changed = load_arch(write_variant(tmp_path, "chg", {"budgets": {"iterations_per_bench": 99}}))
    with pytest.raises(ConfigChanged):
        snapshot_arch(changed, tmp_path / "run")
    with pytest.raises(ConfigChanged):
        snapshot_arch(fake_arch, tmp_path / "run", {"contract_sha": "x"})        # a new pin on an old run


def test_cand_id_and_normalize(fake_arch):
    a = {"int_div": 34, "branch_cost": 5}                       # int_div equals the default -> dropped
    assert normalize(fake_arch, a) == {"branch_cost": 5}
    assert make_cand_id(fake_arch, "g", a) == make_cand_id(fake_arch, "g", {"branch_cost": 5})
    assert make_cand_id(fake_arch, "g1", a) != make_cand_id(fake_arch, "g2", a)


# ------------------------------------------------------------------ splits
def test_window_and_invocation_splits():
    assert window_indices(6, "search") == [0, 2, 4] and window_indices(6, "holdout") == [1, 3, 5]
    assert set(window_indices(6, "search")).isdisjoint(window_indices(6, "holdout"))
    s = invocation_split(["a", "b", "c"])
    assert s["search"] == ["a", "c"] and s["holdout"] == ["b"] and not s["window_only"]
    assert invocation_split(["a"])["window_only"]


def test_strip_holdout_and_assert_search_only():
    from test_labels_store_policy import M
    h = [{"cand_id": "x", "measurements": [M().to_json(), M(split="holdout").to_json()], "final_eval": {"r": 1}}]
    out = strip_holdout(h)
    assert [m["split"] for m in out[0]["measurements"]] == ["search"] and "final_eval" not in out[0]
    with pytest.raises(Exception):
        assert_search_only([M(split="final")])


def test_final_plan_and_seeds(fake_arch):
    plan = default_final_plan(fake_arch, "alpha", {})
    assert [p["name"] for p in plan] == ["holdout_windows", "full_train", "full_ref"]
    assert plan[1]["seeds"] == (0, 1, 2) and layout_seeds(fake_arch, "search") == (0,)


# ------------------------------------------------------------------ proposers
def ctx_for(arch, history=(), anchor=None, seen=()):
    return ProposalContext(arch=arch, bench="alpha", knobs=arch.knobs.enabled(None), features={}, history=list(history),
                           anchor=anchor or {"assignment": {}, "ratio": 1.0}, budget_left={}, seen_binary_sha256=frozenset(),
                           seen_cand_ids=frozenset(seen))


@pytest.mark.parametrize("strategy", ["coordinate", "random", "null_control"])
def test_scripted_valid_deterministic_unique(fake_arch, strategy):
    p = ScriptedProposer(fake_arch, strategy=strategy)
    a = p.propose(ctx_for(fake_arch), 6)
    b = ScriptedProposer(fake_arch, strategy=strategy).propose(ctx_for(fake_arch), 6)
    assert [x.knob_assignment for x in a] == [x.knob_assignment for x in b]
    assert a and len({json.dumps(x.knob_assignment, sort_keys=True) for x in a}) == len(a)
    for pr in a:
        assert fake_arch.knobs.validate_assignment(pr.knob_assignment) == [] and pr.knob_assignment
        assert pr.prediction["expected_speedup"] == 1.0                # scripted moves make no directional claim
    assert all(x.source_id == ("null_control" if strategy == "null_control" else f"scripted:{strategy}") for x in a)


def test_coordinate_is_bounded_delta_from_anchor(fake_arch):
    anchor = {"assignment": {"int_div": 20}, "ratio": 0.95}
    for pr in ScriptedProposer(fake_arch, "coordinate").propose(ctx_for(fake_arch, anchor=anchor), 8):
        changed = {k: v for k, v in {**{"int_div": 20}, **pr.knob_assignment}.items() if v != {"int_div": 20}.get(k, fake_arch.knobs.defaults()[k])}
        assert len(pr.knob_assignment) <= 2        # anchor kept (if non-default) + one coordinate move


def test_llm_proposer_good_fenced_retry_and_failure(fake_arch):
    good = {"proposals": [{"knob_assignment": {"int_div": 10, "int_div_unknown": 1}, "rationale": "r",
                           "prediction": {"expected_speedup": 1.03, "mechanism": "latency", "expected_insn_delta": 0, "risk": "x"}}]}
    class Client:
        def __init__(self, replies): self.replies, self.prompts = list(replies), []
        def prompt(self, text):
            self.prompts.append(text)
            class R: pass
            r = R(); r.result = self.replies.pop(0); return r
    c = Client(["```json\n" + json.dumps(good) + "\n```"])
    out = LLMProposer(fake_arch, client=c).propose(ctx_for(fake_arch), 2)
    assert out[0].prediction["expected_speedup"] == 1.03 and out[0].source_id == "llm"
    c2 = Client(["not json at all", json.dumps(good)])
    assert len(LLMProposer(fake_arch, client=c2).propose(ctx_for(fake_arch), 2)) == 1 and len(c2.prompts) == 2    # one retry
    c3 = Client(["nope", "still nope"])
    with pytest.raises(LLMUnavailable):
        LLMProposer(fake_arch, client=c3).propose(ctx_for(fake_arch), 2)
    c4 = Client([json.dumps({"proposals": [{"knob_assignment": {}, "rationale": "r"}]}), json.dumps(good)])   # missing prediction -> schema error -> retry
    assert len(LLMProposer(fake_arch, client=c4).propose(ctx_for(fake_arch), 2)) == 1


def test_llm_context_never_contains_holdout(fake_arch):
    from test_labels_store_policy import M
    hist = strip_holdout([{"cand_id": "x", "knob_assignment": {}, "source_id": "s",
                           "measurements": [M(0.9).to_json(), M(0.77, split="holdout").to_json(), M(0.5, split="final").to_json()]}])
    seen = []
    class Client:
        def prompt(self, text):
            seen.append(text)
            class R: result = json.dumps({"proposals": []})
            return R()
    LLMProposer(fake_arch, client=Client()).propose(ctx_for(fake_arch, history=hist), 2)
    assert "0.77" not in seen[0] and '"holdout"' not in seen[0] and '"final"' not in seen[0] and "0.9" in seen[0]


def test_composite_falls_back_when_llm_fails_and_keeps_control(fake_arch):
    class Dead:
        def prompt(self, t):
            class R: result = "garbage"
            return R()
    llm = LLMProposer(fake_arch, client=Dead(), retries=0)
    comp = CompositeProposer([("llm", llm), ("s", ScriptedProposer(fake_arch, "coordinate"))], keep_control=True,
                             control=ScriptedProposer(fake_arch, "null_control"))
    out = comp.propose(ctx_for(fake_arch), 4)
    assert comp.fallbacks and out and any(p.source_id == "null_control" for p in out)
    assert len({json.dumps(p.knob_assignment, sort_keys=True) for p in out}) == len(out)


def test_composite_credit_prefers_unexplored_then_winners(fake_arch):
    hist = [{"source_id": "scripted:coordinate", "decision": {"verdict": "accept", "effect": 0.05}} for _ in range(5)]
    assert CompositeProposer.credit(hist, "scripted:coordinate") == (5, 0.05)
    comp = build_proposer(fake_arch)
    order = [n for n, _ in comp._order(hist)]
    assert order[0].startswith("scripted") and comp.members[1][1].source_id == "scripted:random"
    assert getattr(comp._order(hist)[0][1], "source_id") == "scripted:random"      # unexplored source goes first


def test_extract_json():
    assert extract_json('blah {"a": 1} tail') == {"a": 1}
    assert extract_json('```json\n{"a": [1]}\n```') == {"a": [1]}
