#!/usr/bin/env python3
"""Summarize a completed, measurement-valid campaign CSV and draw its chart."""
import argparse
import csv
import json
import math
from pathlib import Path


def summarize(path: Path, suite_path: Path):
    with path.open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    if not rows:
        raise ValueError("result CSV contains no workload rows")
    suite = json.loads(suite_path.read_text())
    expected = {case["id"] for case in suite["cases"]}
    observed = [row.get("benchmark_id") for row in rows]
    if len(observed) != len(set(observed)):
        raise ValueError("result CSV contains duplicate benchmark IDs")
    if set(observed) != expected:
        raise ValueError(f"result CSV must contain the fixed suite exactly; missing={sorted(expected-set(observed))}, extra={sorted(set(observed)-expected)}")
    for field in ("profile_id", "compiler_revision", "hardware_config"):
        values = {row.get(field, "") for row in rows}
        if len(values) != 1 or "" in values:
            raise ValueError(f"result CSV must use one non-empty {field} for the frozen comparison")
    included = []
    for row in rows:
        if row.get("measurement_valid", "").lower() != "true":
            raise ValueError(f"{row.get('benchmark_id')}: measurement_valid is not true")
        if row.get("correctness_status", "").lower() != "pass":
            raise ValueError(f"{row.get('benchmark_id')}: correctness_status is not pass")
        stock, proposed = int(row["stock_cycles"]), int(row["proposed_cycles"])
        if stock <= 0 or proposed <= 0:
            raise ValueError(f"{row.get('benchmark_id')}: cycle counts must be positive")
        speedup = stock / proposed
        if not math.isclose(speedup, float(row["speedup"]), rel_tol=1e-4):
            raise ValueError(f"{row.get('benchmark_id')}: recorded speedup does not match cycles")
        included.append({**row, "speedup": speedup})
    families = {}
    for row in included:
        families.setdefault(row["family"], []).append(row["speedup"])
    family_gmeans = {family: math.exp(sum(math.log(x) for x in values) / len(values))
                     for family, values in families.items()}
    overall = math.exp(sum(math.log(x) for x in family_gmeans.values()) / len(family_gmeans))
    classes = {name: [] for name in ("improved", "unchanged", "regressed")}
    cases = []
    for row in included:
        speedup = row["speedup"]
        label = "improved" if speedup > 1.005 else "regressed" if speedup < 0.995 else "unchanged"
        classes[label].append(row["benchmark_id"])
        cases.append({"benchmark_id": row["benchmark_id"], "family": row["family"],
                      "speedup": speedup,
                      "generated_code_changed": row["generated_code_changed"].lower() == "true"})
    return {"workloads": len(included), "family_geometric_means": family_gmeans,
            "equal_family_geometric_mean_speedup": overall, "classification": classes,
            "cases": cases}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("--suite", type=Path, required=True, help="fixed benchmark suite manifest")
    parser.add_argument("--json", type=Path, default=Path("summary.json"))
    parser.add_argument("--chart", type=Path, default=Path("speedup.png"))
    args = parser.parse_args()
    result = summarize(args.csv, args.suite)
    args.json.write_text(json.dumps(result, indent=2) + "\n")
    try:
        import matplotlib.pyplot as plt
    except ImportError as exc:
        raise SystemExit("matplotlib is required to render the chart") from exc
    cases = result["cases"]
    colors = ["#247a56" if c["speedup"] > 1.005 else "#a64242" if c["speedup"] < 0.995 else "#667085" for c in cases]
    fig, ax = plt.subplots(figsize=(max(12, len(cases) * 0.58), 6))
    ax.bar([c["benchmark_id"] for c in cases], [c["speedup"] for c in cases], color=colors)
    ax.axhline(1.0, color="black", linewidth=1)
    ax.set_ylabel("Speedup (stock GCC / proposed cycles)")
    ax.set_title(f"Rocket + Saturn integrated model: family-balanced GMean {result['equal_family_geometric_mean_speedup']:.3f}×")
    ax.tick_params(axis="x", rotation=65)
    fig.tight_layout()
    fig.savefig(args.chart, dpi=180)
    print(json.dumps({"equal_family_geometric_mean_speedup": result["equal_family_geometric_mean_speedup"],
                      "classification": result["classification"], "json": str(args.json), "chart": str(args.chart)}, indent=2))


if __name__ == "__main__":
    main()
