"""End-to-end tests of the loop on the fake target (no SPEC, no toolchain)."""
import json
import threading
from pathlib import Path

import pytest

from uloop import registry
from uloop import stages as S
from uloop.config import load_arch, snapshot_arch
from uloop.executor import LocalExecutor
from uloop.interfaces import BinaryArtifact, Measurement
from uloop.loop import BenchLoop, Opts, run_benchmark, run_campaign
from uloop.provenance.store import HoldoutError, PreregistrationError, RunStore
from uloop.stages.common import STOCK_ID

from conftest import write_variant


def run(arch, tmp, bench="alpha", **kw):
    o = Opts(run_id=kw.pop("run_id", "r"), wait_s=2, **kw)
    return run_benchmark(arch, bench, str(tmp), LocalExecutor(), o)


def store_for(tmp, bench="alpha", run_id="r"):
    return RunStore(Path(tmp) / run_id / bench)


@pytest.fixture(scope="module")
def done(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("run")
    arch = load_arch("fake")
    res = run(arch, tmp, "alpha", iterations=10, per_round=3, null_n=3)
    return arch, tmp, res


def test_full_run_status_and_winner(done):
    arch, tmp, res = done
    assert res["status"] == "done" and res["winner"]
    st = store_for(tmp)
    fz = st.get("frozen.json")
    assert fz["winner"]["cand_id"] == res["winner"] and fz["sha256"]
    assert {s["step"]: s["state"] for s in res["steps"]} == {"holdout_windows": "DONE", "full_train": "DONE", "full_ref": "DONE"}
    assert res["confirmation"]["confirmed"] in (True, False) and "reason" in res["confirmation"]


def test_every_prediction_precedes_its_first_build(done):
    arch, tmp, _ = done
    st = store_for(tmp)
    n = 0
    for d in (Path(st.root) / "cands").iterdir():
        if d.name == STOCK_ID or d.name.startswith("nov-"):
            continue
        p = st.prediction(d.name)
        fb = st.get(f"cands/{d.name}/first_build.json", None)
        if fb:
            assert p["registered_at"] < fb["built_at"], d.name
            n += 1
    assert n >= 8


def test_labels_single_and_closed_everywhere(done):
    from uloop.provenance.labels import allowed_labels
    arch, tmp, _ = done
    st = store_for(tmp)
    for f in (Path(st.root) / "cands").glob("*/evals/*.json"):
        rec = json.loads(f.read_text())
        for m in rec.get("measurements", []):
            Measurement.from_json(m)                    # validates label in the closed set
            assert m["label"] == rec["label"]
    labels = {json.loads(f.read_text()).get("label") for f in (Path(st.root) / "cands").glob("*/decision.json")} - {None, "none", ""}
    assert labels <= allowed_labels()


def test_holdout_opened_once_and_after_freeze(done):
    _, tmp, _ = done
    st = store_for(tmp)
    h = st.get("holdout.opened.json")
    assert h["frozen_sha256"] == st.get("frozen.json")["sha256"]
    assert len(st.read_jsonl("holdout.log.jsonl")) == 1


def test_search_decisions_use_only_search_split(done):
    _, tmp, _ = done
    st = store_for(tmp)
    for d in (Path(st.root) / "cands").glob("*/evals/*.json"):
        rec = json.loads(d.read_text())
        if rec.get("state") == "DONE" and rec["split"] != "search":
            cid = d.parent.parent.name
            fz = st.get("frozen.json")
            assert cid == fz["winner"]["cand_id"] or cid.startswith("nov-")   # holdout/final only ever touch the frozen winner and its ablations


def test_proposer_history_has_no_holdout(done):
    from uloop.stages.propose import history_rows
    _, tmp, _ = done
    for h in history_rows(store_for(tmp)):
        assert {m["split"] for m in h["measurements"]} <= {"search"}


def test_invalid_candidates_are_dead_not_ranked(done):
    _, tmp, _ = done
    st = store_for(tmp)
    for d in (Path(st.root) / "cands").glob("*/proposal.json"):
        p = json.loads(d.read_text())
        if p["knob_assignment"].get("bad_flag"):
            dec = st.get(f"cands/{p['cand_id']}/decision.json")
            assert dec["verdict"] == "invalid" and dec["ratio"] is None


def test_null_candidates_never_become_anchor_or_winner(done):
    _, tmp, res = done
    st = store_for(tmp)
    nulls = {json.loads(p.read_text())["cand_id"] for p in (Path(st.root) / "cands").glob("*/proposal.json") if json.loads(p.read_text()).get("null_control")}
    assert len(nulls) >= 1
    assert res["winner"] not in nulls and st.get("state.json")["anchor"]["cand_id"] not in nulls


def test_report_cells_labelled_with_null_control(done):
    _, tmp, _ = done
    out = S.report(str(Path(tmp) / "r"), ["alpha"])
    row = out["rows"][0]
    assert "[model]" in row["perbench_search"] and "n=" in row["perbench_search"]
    assert "[model]" in row["perbench_holdout_windows"] and "seeds=0,1,2" in row["perbench_full_train"]
    assert "n_null=" in row["selection_bias_null"] and row["novelty_status"] != "-"
    assert "optimistic by selection" in Path(out["path"]).parent.joinpath("NOTE.txt").read_text()


def test_novelty_decomposition_runs_and_classifies(done):
    _, tmp, _ = done
    nv = store_for(tmp).get("novelty/novelty.json")
    assert nv["novelty_status"] in ("conventional-flag-equivalent", "conventional-cost-tuning", "uarch-aware", "unclear", "not-measured")
    assert any(k.startswith("stock_flag:") for k in nv["variants"])


def test_resume_is_idempotent_no_rebuilds(tmp_path):
    arch = load_arch("fake")
    r1 = run(arch, tmp_path, "alpha", iterations=6, per_round=3, null_n=0)
    st = store_for(tmp_path)
    cands1 = sorted(p.name for p in (Path(st.root) / "cands").iterdir())
    builds1 = {p: p.stat().st_mtime_ns for p in Path(st.root).glob("cands/*/binary.*.json")}
    preds1 = st.read_jsonl("predictions.jsonl")
    r2 = run(arch, tmp_path, "alpha", iterations=6, per_round=3, null_n=0)
    assert r2["winner"] == r1["winner"] and r2["frozen"] == r1["frozen"]
    assert sorted(p.name for p in (Path(st.root) / "cands").iterdir()) == cands1
    assert {p: p.stat().st_mtime_ns for p in Path(st.root).glob("cands/*/binary.*.json")} == builds1
    assert st.read_jsonl("predictions.jsonl") == preds1


def test_stop_then_resume_same_candidates(tmp_path):
    arch = load_arch("fake")
    (Path(tmp_path) / "r").mkdir(parents=True, exist_ok=True)
    (Path(tmp_path) / "r" / "STOP").write_text("")
    r0 = run(arch, tmp_path, "alpha", iterations=6, per_round=3)
    assert r0["status"] == "stopped"
    (Path(tmp_path) / "r" / "STOP").unlink()
    r1 = run(arch, tmp_path, "alpha", iterations=6, per_round=3, null_n=0)
    assert r1["status"] == "done"


def test_resume_refuses_changed_arch(tmp_path):
    from uloop.config import ConfigChanged
    run(load_arch("fake"), tmp_path, "alpha", iterations=3, per_round=3, null_n=0, final=False)
    changed = load_arch(write_variant(tmp_path, "chg", {"policy": {"promote_delta": 0.02}}))
    with pytest.raises(ConfigChanged):
        run(changed, tmp_path, "alpha", iterations=3, per_round=3, null_n=0, final=False)


def test_build_refuses_without_prediction(tmp_path):
    arch = load_arch("fake")
    run(arch, tmp_path, "alpha", iterations=3, per_round=3, null_n=0, final=False)
    st = store_for(tmp_path)
    arch_path = str(st.path("config.snapshot/arch.json"))
    st.put("cands/ghost/proposal.json", {"cand_id": "ghost", "knob_assignment": {"peel": True}, "source_id": "x", "conventional": True})
    S.apply_candidate(str(st.root), arch_path, "ghost")
    with pytest.raises(PreregistrationError):
        S.build_binary(str(st.root), arch_path, "ghost", "alpha", 0)


def test_holdout_evaluation_refused_before_freeze(tmp_path):
    arch = load_arch("fake")
    run(arch, tmp_path, "alpha", iterations=3, per_round=3, null_n=0, final=False)
    st = store_for(tmp_path)
    cid = next(p.parent.name for p in Path(st.root).glob("cands/*/decision.json") if p.parent.name != STOCK_ID)
    with pytest.raises(HoldoutError):
        S.evaluate(str(st.root), str(st.path("config.snapshot/arch.json")), cid, "alpha", "fake_search", "holdout", "train", "window-sampled")


def test_no_search_evaluator_means_unrankable(tmp_path):
    arch = load_arch(write_variant(tmp_path, "nosearch", {"evaluators": [
        {"id": "p", "kind": "fake", "label": "model", "role": "prune", "opts": {"metric": "icount_ratio_vs_control"}}]}))
    res = run(arch, tmp_path, "alpha", iterations=3, per_round=3, null_n=0)
    st = store_for(tmp_path)
    decs = [st.get(f"cands/{p.parent.name}/decision.json") for p in Path(st.root).glob("cands/*/proposal.json")]
    assert decs and all(d["verdict"] in ("unrankable", "invalid") for d in decs)
    assert res["winner"] is None


def test_external_wait_then_resume(tmp_path):
    arch = load_arch(write_variant(tmp_path, "ext", {"evaluators": [
        {"id": "fake_search", "kind": "fake", "label": "model", "role": "search",
         "opts": {"hidden_by_bench": {"alpha": {"unroll": [4, 0.2]}}, "noise_sd": 0.003}},
        {"id": "fake_final", "kind": "fake", "label": "model", "role": "final",
         "opts": {"external": True, "hidden_by_bench": {"alpha": {"unroll": [4, 0.1]}}}}]}))
    r1 = run(arch, tmp_path, "alpha", iterations=6, per_round=3, null_n=0, novelty=False)
    if r1["winner"] is None:
        pytest.skip("no winner in this tiny search")
    assert r1["status"] == "waiting_external"
    assert {s["step"]: s["state"] for s in r1["steps"]}["full_train"] == "EXTERNAL_WAIT"
    for p in Path(tmp_path).glob("r/alpha/cands/*/tickets/*.json"):
        key = json.loads(p.read_text())["key"][:12]
        d = Path(tmp_path) / "r" / "alpha" / "evaluators" / "x"
    ext = Path(tmp_path) / "r" / "alpha" / "ext"
    ext.mkdir(exist_ok=True)
    for p in Path(tmp_path).glob("r/alpha/cands/*/tickets/*.json"):
        (ext / f"{json.loads(p.read_text())['key'][:12]}.go").write_text("")
    r2 = run(arch, tmp_path, "alpha", iterations=6, per_round=3, null_n=0, novelty=False)
    assert {s["step"]: s["state"] for s in r2["steps"]}["full_train"] == "DONE"


def test_disk_guard_pauses(tmp_path):
    arch = load_arch(write_variant(tmp_path, "disk", {"budgets": {"disk": {"stop_free_gb": 10 ** 9}}}))
    res = run(arch, tmp_path, "alpha", iterations=3)
    assert res["status"] == "paused_disk"


def test_duplicate_binary_is_deduplicated(tmp_path):
    class ConstBuilder:
        name = "const"; supports_layout_seed = True
        def build(self, arch, bench, spec, layout_seed, out_dir):
            p = Path(out_dir) / f"{bench}.{layout_seed}.bin"
            p.write_bytes(b"identical" + str(layout_seed).encode())
            import hashlib
            return BinaryArtifact(str(p), hashlib.sha256(p.read_bytes()).hexdigest(), bench, spec.compiler_id, tuple(spec.extra_flags), layout_seed)
    class OkValidator:
        name = "ok"
        def validate(self, arch, binary, oracle):
            return {"ok": True, "label": "qemu-functional", "checks": {}}
    if "const" not in registry.BUILDERS:
        registry.BUILDERS.register("const", ConstBuilder)
        registry.VALIDATORS.register("ok", OkValidator)
    arch = load_arch(write_variant(tmp_path, "dd", {"plugins": {"builder": "const", "validator": "ok"}}))
    res = run(arch, tmp_path, "alpha", iterations=4, per_round=4, null_n=0, final=False)
    st = store_for(tmp_path)
    states = {json.loads(p.read_text())["state"] for p in Path(st.root).glob("cands/*/state.json")}
    assert states == {"identical_to_control"}                  # every candidate's binary == the stock binary: nothing measured
    assert not list(Path(st.root).glob("cands/*/evals/*.json"))


def test_campaign_priority_shared_cache_and_report(tmp_path):
    from uloop.toy.fake_target import FakeTuneEdit
    arch = load_arch("fake")
    FakeTuneEdit.builds = 0
    out = run_campaign(arch, ["alpha", "beta", "gamma"], str(tmp_path), LocalExecutor(),
                       Opts(run_id="c", iterations=8, per_round=4, null_n=2, wait_s=2, parallel_benchmarks=3, novelty=False))
    assert set(out["results"]) == {"alpha", "beta", "gamma"} and all(r["status"] == "done" for r in out["results"].values())
    tsv = Path(out["report"]).read_text().splitlines()
    assert tsv[0].startswith("bench\tstock") and [l.split("\t")[0] for l in tsv[1:]] == ["beta", "alpha", "gamma"]   # priority first
    shared = [p for p in (Path(tmp_path) / "c" / "shared" / "compilers").glob("*.json")
              if json.loads(p.read_text())["receipt"].get("backend") == "fake_tune"]
    assert FakeTuneEdit.builds == len(shared) > 0               # each distinct tune vector is built exactly once, shared across benchmarks
    # one candidate set per benchmark: per-benchmark run dirs are independent
    assert len({json.loads((Path(tmp_path) / "c" / b / "frozen.json").read_text())["sha256"] for b in ("alpha", "beta", "gamma")}) == 3


def test_generalized_candidate_is_seeded_and_reported(tmp_path):
    arch = load_arch(write_variant(tmp_path, "gen", {"generalized": {"assignment": {"int_div": 20, "branch_cost": 6},
                                                                       "prediction": {"expected_speedup": 1.01, "mechanism": "generalized", "expected_insn_delta": 0, "risk": "n/a"}}}))
    res = run(arch, tmp_path, "alpha", iterations=6, per_round=3, null_n=0, final=False)
    st = store_for(tmp_path)
    gen = [p for p in Path(st.root).glob("cands/*/proposal.json") if json.loads(p.read_text())["source_id"] == "generalized"]
    assert len(gen) == 1 and st.get(f"cands/{gen[0].parent.name}/decision.json")["verdict"] in ("accept", "inconclusive", "reject", "below_resolution")


def test_stage_resources_are_declared():
    for st in (S.prepare_base, S.apply_candidate, S.build_binary, S.validate_functional, S.novelty_ablate):
        assert getattr(st, "_chia_options", {}).get("resources", {}).get("riscv_build") == 1 or not hasattr(st, "_chia_options")
    assert all(hasattr(f, "chia_remote") for f in S.ALL)           # every stage is a CHIA step


def test_global_mode_and_generalized_column(tmp_path):
    from uloop.loop import run_global
    arch = load_arch("fake")
    g = run_global(arch, str(tmp_path), LocalExecutor(), Opts(run_id="g", iterations=8, per_round=4, null_n=0, wait_s=2), ["alpha", "beta"])
    assert g["status"] == "done" and g["winner"] and set(g["per_bench"]) == {"alpha", "beta"}
    st = RunStore(Path(tmp_path) / "g" / "global")
    gen = st.get("generalized_by_bench.json")
    assert set(gen) == {"alpha", "beta"} and all(m["label"] == "model" and m["split"] == "search" for m in gen.values())
    dec = st.get(f"cands/{g['winner']}/decision.json")
    assert dec["label"] == "model"                                   # geomean of same-label ratios
    run_benchmark(arch, "alpha", str(tmp_path), LocalExecutor(), Opts(run_id="g", iterations=5, per_round=3, null_n=0, wait_s=2, novelty=False))
    row = S.report(str(Path(tmp_path) / "g"), ["alpha"])["rows"][0]
    assert "[model]" in row["generalized_model"] and "bound_minus" not in row and "ratio (model, search split)" in row["bound_minus_generalized"]


def test_plugins_edit_owns_whole_assignment(tmp_path):
    seen = []
    class Whole:
        name = "whole"
        def validate(self, arch, a): return []
        def apply(self, arch, a):
            from uloop.interfaces import CompilerSpec
            seen.append(dict(a))
            return CompilerSpec("w" + str(len(seen)), None, tuple(f"-D{k}={v}" for k, v in sorted(a.items())), arch.gcc["tune_name"], {"backend": "whole"})
    if "whole" not in registry.EDIT_BACKENDS:
        registry.EDIT_BACKENDS.register("whole", Whole)
    arch = load_arch(write_variant(tmp_path, "wh", {"plugins": {"edit": "whole"}}))
    run(arch, tmp_path, "alpha", iterations=4, per_round=4, null_n=0, final=False)
    assert seen and any(len(a) >= 1 for a in seen)
    assert {k for a in seen for k in a} <= set(arch.knobs.by_id())          # got full assignments, incl. tune_field + flag knobs together
