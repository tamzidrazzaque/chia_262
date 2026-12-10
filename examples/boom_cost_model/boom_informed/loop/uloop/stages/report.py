"""S11 report [cpu]: per-benchmark upper-bound table. One label per cell (value [label] n CI seeds), selection-bias
note and shuffled-null control beside every column. Written into the run dir (private), never to the repo."""
from __future__ import annotations

import json
import math
from pathlib import Path

from ..chia_compat import ChiaFunction
from ..interfaces import Measurement
from ..policy import null_control_summary
from ..provenance.labels import fmt_cell
from ..provenance.store import RunStore
from .common import final_rel

COLS = ["bench", "stock", "generalized_model", "perbench_search", "perbench_holdout_windows", "perbench_full_train",
        "perbench_ref", "bound_minus_generalized", "novelty_status", "three_key", "selection_bias_null"]
NOTE = ("Per-benchmark winners are optimistic by selection (best of N evaluated candidates on the search split). "
        "The null column estimates that bias with random in-schema candidates run through the same pipeline. "
        "Cells never mix labels; '-' means not measured, UNSUPPORTED/EXTERNAL_WAIT are reported as such.")


def _cell_from_step(store: RunStore, step: str, cid: str, bench: str):
    r = store.get(final_rel(bench, step, cid), None)
    if not r:
        return "-", None
    if r.get("state") != "DONE":
        return f"{r['state']}" + (f" ({r.get('reason')})" if r.get("reason") else f" [{r.get('label','?')}]"), None
    m = Measurement.from_json(r["aggregate"])
    return fmt_cell(m) + (f" layout={r['layout_controls']}" if r.get("layout_controls") == "unavailable" else ""), m


def bench_row(store: RunStore, bench: str, generalized: dict | None) -> dict:
    row = {c: "-" for c in COLS}
    row["bench"] = bench
    row["stock"] = "1.0000 (control; ratio = 1 by construction)"
    fz = store.get("frozen.json", None)
    if not fz or not fz.get("winner"):
        row["perbench_search"] = "no accepted candidate (stock kept)" if fz else "-"
        row["selection_bias_null"] = _null(store, None)
        return row
    w = fz["winner"]
    cid = w["cand_id"]
    sd = w["search_decision"]
    sm = Measurement(sd["label"], "time_ratio_vs_control", sd["ratio"], sd["n"], tuple(sd["ci95"]) if sd["ci95"] else None, None,
                     "search", "train", "window-sampled", tuple(sd["layout_seeds"]))
    row["perbench_search"] = fmt_cell(sm) + f" src={w['source_id']}"
    h, hm = _cell_from_step(store, "holdout_windows", cid, bench)
    ft, ftm = _cell_from_step(store, "full_train", cid, bench)
    rf, _ = _cell_from_step(store, "full_ref", cid, bench)
    row.update(perbench_holdout_windows=h, perbench_full_train=ft, perbench_ref=rf)
    if generalized and bench in generalized:
        g = Measurement.from_json(generalized[bench])
        row["generalized_model"] = fmt_cell(g)
        if g.label == sm.label and g.split == sm.split:
            row["bound_minus_generalized"] = f"{sm.value - g.value:+.4f} ratio ({sm.label}, search split)"
        else:
            row["bound_minus_generalized"] = "n/a (different label/split)"
    nv = store.get("novelty/novelty.json", None)
    if nv:
        row["novelty_status"] = nv["novelty_status"] + (f" (~{nv.get('matching_control')})" if nv.get("matching_control") else "")
    c = store.get("final/confirmation.json", None)
    if c:
        row["three_key"] = ("confirmed" if c["confirmed"] else "not confirmed") + f": {c['reason']}"
    row["selection_bias_null"] = _null(store, sd["ratio"])
    return row


def _null(store: RunStore, winner_ratio) -> str:
    base = store.path("cands")
    ratios = []
    for d in sorted(base.iterdir()) if base.exists() else []:
        p = store.get(f"cands/{d.name}/proposal.json", None)
        dec = store.get(f"cands/{d.name}/decision.json", None)
        if p and p.get("source_id") == "null_control" and dec and dec.get("ratio"):
            ratios.append(dec["ratio"])
    if not ratios:
        return "no null candidates evaluated (selection bias NOT estimated)"
    if winner_ratio is None:
        return f"n_null={len(ratios)} best_null={min(ratios):.4f}"
    s = null_control_summary(ratios, winner_ratio)
    return (f"n_null={s['n_null']} best_null={s['best_null_ratio']:.4f} E[best-of-n null]={s['expected_best_of_n_null']:.4f} "
            f"p={s['p_null_best_of_n_at_least_as_good']:.3f}")


@ChiaFunction(num_cpus=1, max_retries=0)
def report(run_root: str, benches: list, out_name: str = "report") -> dict:
    root = Path(run_root)
    gen_p = root / "global" / "generalized_by_bench.json"
    generalized = json.loads(gen_p.read_text()) if gen_p.exists() else None
    rows = []
    for b in benches:
        d = root / b
        if not d.exists():
            rows.append({**{c: "-" for c in COLS}, "bench": b})
            continue
        rows.append(bench_row(RunStore(d), b, generalized))
    out = root / out_name
    out.mkdir(parents=True, exist_ok=True)
    tsv = "\t".join(COLS) + "\n" + "\n".join("\t".join(str(r[c]).replace("\t", " ") for c in COLS) for r in rows) + "\n"
    (out / "table.tsv").write_text(tsv)
    (out / "table.json").write_text(json.dumps({"columns": COLS, "rows": rows, "note": NOTE}, indent=1))
    (out / "NOTE.txt").write_text(NOTE + "\n")
    return {"rows": rows, "path": str(out / "table.tsv"), "note": NOTE}
