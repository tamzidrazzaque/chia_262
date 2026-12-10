"""Stages as real @ChiaFunction steps on a local Ray; toy-kernel end-to-end on the host cross toolchain + qemu-user."""
import json
import os
from pathlib import Path

import pytest

from uloop.chia_compat import HAVE_CHIA, init_local_ray
from uloop.config import load_arch
from uloop.executor import LocalExecutor, make_executor
from uloop.loop import Opts, run_benchmark
from uloop.provenance.store import RunStore

TOOLCHAIN = Path("/home/eecs/trazzaque/spec2017-research/toolchain/bin/riscv64-unknown-linux-gnu-gcc")
QEMU_DIR = Path("/scratch/trazzaque/SLICE/boom-research/p3-anish-ablation/qemu-build")


@pytest.mark.skipif(not HAVE_CHIA, reason="chia/ray not importable (set ULOOP_CHIA_PATH, use a ray python)")
def test_fake_bench_on_local_ray_via_chia_functions(tmp_path):
    assert init_local_ray(num_cpus=4)
    import ray
    try:
        ex = make_executor("chia")
        assert ex.kind == "chia"
        arch = load_arch("fake")
        res = run_benchmark(arch, "beta", str(tmp_path), ex, Opts(run_id="ray", iterations=5, per_round=3, null_n=0, wait_s=2, novelty=False))
        assert res["status"] == "done" and res["winner"]
        # the resource-labelled stage really ran as a ray task: resource options are declared on the CHIA function
        from uloop import stages as S
        assert S.build_binary._chia_options["resources"] == {"riscv_build": 1}
        assert S.propose._chia_options["num_cpus"] == 1
        # same result locally (determinism of the whole pipeline independent of the executor)
        res2 = run_benchmark(arch, "beta", str(tmp_path), LocalExecutor(), Opts(run_id="loc", iterations=5, per_round=3, null_n=0, wait_s=2, novelty=False))
        assert res2["winner"] == res["winner"] and res2["frozen"] == res["frozen"]
    finally:
        ray.shutdown()


@pytest.mark.skipif(not (TOOLCHAIN.exists() and (QEMU_DIR / "qemu-riscv64").exists()), reason="host cross toolchain/qemu plugin missing")
def test_toy_kernel_end_to_end_qemu_icount(tmp_path):
    arch = load_arch("toy-qemu")
    res = run_benchmark(arch, "toykernel", str(tmp_path), LocalExecutor(), Opts(run_id="toy", iterations=6, per_round=3, null_n=1, wait_s=120))
    assert res["status"] == "done"
    st = RunStore(tmp_path / "toy" / "toykernel")
    # 1. prune rung is a real qemu-icount measurement with its own label; the search rung is an explicit [model]
    seen = set()
    for f in (Path(st.root) / "cands").glob("*/evals/*.json"):
        rec = json.loads(f.read_text())
        for m in rec.get("measurements", []):
            seen.add((rec["evaluator"], m["label"], m["metric"]))
            assert m["control_id"] == rec["control_sha256"]
    assert ("qemu_icount", "qemu-icount", "icount_ratio_vs_control") in seen and ("toy_model", "model", "time_ratio_vs_control") in seen
    # 2. a real functional check ran under QEMU
    v = st.get("cands/stock/validation.toykernel.s0.json")
    assert v["ok"] and v["label"] == "qemu-functional" and v["checks"]["no_forbidden_insn"]
    # 3. unrolling must win and must be flagged as an existing GCC flag
    assert res["winner"] and "unroll" in st.get(f"cands/{res['winner']}/proposal.json")["knob_assignment"]
    assert res["novelty"]["novelty_status"] == "conventional-flag-equivalent"
    # 4. the explanation fields are filled from evidence (static asm diff from objdump)
    an = st.get(f"cands/{res['winner']}/analysis.json")
    assert "mnemonic_delta" in an["features"]["static_asm_core"] and an["labels"]["static_asm_core"] == "static-asm"
    assert an["explanation"]["predicted_vs_measured"]["label"] == "model"
    # 5. layout seeds: winner and stock were relinked with two seeds, different binaries
    shas = {json.loads(p.read_text())["sha256"] for p in Path(st.root).glob(f"cands/{res['winner']}/binary.toykernel.s*.json")}
    assert len(shas) == 2
    # 6. 3-key confirmation and report present
    assert res["confirmation"]["confirmed"]
    from uloop import stages as S
    row = S.report(str(tmp_path / "toy"), ["toykernel"])["rows"][0]
    assert "[model]" in row["perbench_full_train"]
