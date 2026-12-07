#!/usr/bin/env python3
"""Validate the frozen integrated model and emit explicit GCC parameter flags."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any


HERE = Path(__file__).resolve().parent
MODEL = HERE / "model.json"
INVENTORY = HERE / "inventory.json"
SUITE = HERE / "benchmark-suite.json"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text())
    if not isinstance(value, dict):
        raise ValueError(f"expected JSON object: {path}")
    return value


def validate(repo: Path) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    repo = repo.resolve()
    model = load_json(MODEL)
    inventory = load_json(INVENTORY)
    suite = load_json(SUITE)
    if model.get("schema") != "saturn-integrated-cost-model-v1":
        raise ValueError("unsupported integrated model schema")
    if model.get("reference_hierarchy", {}).get("current_rolling_baseline") != "saturn_parent":
        raise ValueError("experimental V1 must not silently replace the rolling baseline")
    if model.get("reference_hierarchy", {}).get("current_integrated_baseline") is not None:
        raise ValueError("no integrated candidate may be called accepted before promotion")
    profiles = model.get("profiles")
    expected = {"saturn_parent_control", "integrated-chia-v1", "entry8_ablation", "div_element4_ablation"}
    if not isinstance(profiles, dict) or set(profiles) != expected:
        raise ValueError("profile set must contain the parent, integrated candidate, and both ablations")
    keys = set(profiles["saturn_parent_control"])
    for name, values in profiles.items():
        if not isinstance(values, dict) or set(values) != keys:
            raise ValueError(f"profile parameter schema mismatch: {name}")
        if any(not isinstance(v, int) or v < 0 for v in values.values()):
            raise ValueError(f"profile has a nonnegative integer parameter violation: {name}")
    if profiles["integrated-chia-v1"] != {
        k: (8 if k == "riscv-saturn-direct-strided-entry-cost" else
            4 if k == "riscv-saturn-int-div-element-cost" else v)
        for k, v in profiles["saturn_parent_control"].items()
    }:
        raise ValueError("integrated V1 must differ from the parent only by entry=8 and DIV/REM element=4")
    refs = [model["reference_hierarchy"]["stock_gcc"]["provenance_manifest"],
            model["reference_hierarchy"]["numerical_only_28_parameter"]["historical_record"],
            {"path": model["reference_hierarchy"]["integrated_chia_v1"]["profile_path"],
             "sha256": model["reference_hierarchy"]["integrated_chia_v1"]["profile_sha256"]},
            model["evaluation_record"]["local_matrix"],
                model["evaluation_record"]["stock_vs_saturn_compile_screen"],
            model["evaluation_record"]["integrated_v1_initial_evaluation"],
            model["evaluation_record"]["mixed_kernel_interaction"],
            inventory["registry_binding"]]
    for ref in refs:
        rel = ref["path"]
        path = repo / rel
        if not path.is_file() or sha256(path) != ref["sha256"]:
            raise ValueError(f"missing or changed hash-bound reference: {rel}")
    legacy_audit = inventory.get("legacy_28_parameter_audit", {})
    legacy_source = repo / legacy_audit.get("source", "")
    if len(legacy_audit.get("parameters", [])) != 28:
        raise ValueError("inventory must account for all 28 legacy GCC cost parameters")
    if not legacy_source.is_file() or sha256(legacy_source) != legacy_audit.get("source_sha256"):
        raise ValueError("legacy 28-parameter source index is missing or changed")
    for item in legacy_audit["parameters"]:
        report = repo / item["report"]
        if (not report.is_file() or sha256(report) != item.get("report_sha256")
                or item["v1_treatment"] != "leave parent/default behavior; no V1 override"):
            raise ValueError(f"legacy parameter audit coverage or V1 treatment invalid: {item['name']}")
    profile = load_json(repo / model["reference_hierarchy"]["integrated_chia_v1"]["profile_path"])
    coefficient_map = {
        "indexed_setup_per_vector_op": "riscv-saturn-indexed-setup-per-vector-op-cost",
        "direct_strided_issue": "riscv-saturn-direct-strided-issue-cost",
        "direct_strided_request": "riscv-saturn-direct-strided-request-cost",
        "direct_strided_entry": "riscv-saturn-direct-strided-entry-cost",
        "int_div_issue": "riscv-saturn-int-div-issue-cost",
        "int_div_element": "riscv-saturn-int-div-element-cost",
    }
    legacy = profile.get("coefficients", {})
    if any(legacy.get(old) != profiles["integrated-chia-v1"].get(new)
           for old, new in coefficient_map.items()):
        raise ValueError("integrated profile does not match its frozen legacy factorial profile")
    registry = load_json(repo / inventory["registry_binding"]["path"])
    if registry.get("registry_id") != inventory["registry_binding"]["registry_id"]:
        raise ValueError("research registry identity changed")
    if len(registry.get("entries", [])) != inventory["registry_binding"]["entry_count"]:
        raise ValueError("inventory registry entry count changed")
    current_registry_ids = {x["id"] for x in registry["entries"]}
    inventory_registry_ids = {x["id"] for x in inventory["registered_proposals"]}
    if current_registry_ids != inventory_registry_ids:
        raise ValueError("integrated inventory must cover every registry mechanism entry")
    if suite.get("schema") != "saturn-integrated-benchmark-suite-v1":
        raise ValueError("unsupported benchmark suite schema")
    if set(suite.get("sets", {})) != {"calibration", "validation", "reserved_generalization"}:
        raise ValueError("suite must separate calibration, validation, and reserved generalization")
    if "numerical_only_28_parameter" not in suite.get("comparison_roles", []):
        raise ValueError("the conventional numerical-only control must remain in the comparison suite")
    return model, inventory, suite


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[4])
    parser.add_argument("--profile", choices=("saturn_parent_control", "integrated-chia-v1",
                                               "entry8_ablation", "div_element4_ablation"),
                        default="integrated-chia-v1")
    parser.add_argument("--emit-params", action="store_true")
    args = parser.parse_args()
    model, _, _ = validate(args.repo)
    values = model["profiles"][args.profile]
    if args.emit_params:
        print(" ".join(f"--param={name}={value}" for name, value in values.items()))
    else:
        print(json.dumps({"model_id": model["model_id"], "profile": args.profile,
                          "status": model["status"],
                          "rolling_baseline": model["reference_hierarchy"]["current_rolling_baseline"],
                          "parameters": values}, indent=2))


if __name__ == "__main__":
    main()
