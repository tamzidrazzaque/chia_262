"""Validate and render modular Saturn comprehensive V2 GCC profiles."""
from __future__ import annotations

import argparse
import copy
import json
import re
from pathlib import Path

SCHEMA = "saturn-gcc-comprehensive-cost-profile-v2"
TUNE = "saturn-refv256d128"
PARAMS = {
    "contiguous_beat_bits": "riscv-saturn-contiguous-beat-bits",
    "contiguous_load_extra_beat": "riscv-saturn-contiguous-load-extra-beat-cost",
    "contiguous_store_extra_beat": "riscv-saturn-contiguous-store-extra-beat-cost",
    "contiguous_load_beat_service": "riscv-saturn-contiguous-load-beat-service-cost",
    "contiguous_store_beat_service": "riscv-saturn-contiguous-store-beat-service-cost",
    "segmented_load_residual_service": "riscv-saturn-segmented-load-residual-service-cost",
    "indexed_setup_per_vector_op": "riscv-saturn-indexed-setup-per-vector-op-cost",
    "direct_strided_issue": "riscv-saturn-direct-strided-issue-cost",
    "direct_strided_load_request": "riscv-saturn-direct-strided-request-cost",
    "direct_strided_store_request": "riscv-saturn-direct-strided-store-request-cost",
    "direct_strided_entry": "riscv-saturn-direct-strided-entry-cost",
    "direct_strided_load_entry": "riscv-saturn-direct-strided-load-entry-cost",
    "direct_strided_scalar_control": "riscv-saturn-direct-strided-scalar-control",
    "direct_strided_vector_control": "riscv-saturn-direct-strided-vector-control",
    "direct_strided_scalar_backedge_control": "riscv-saturn-direct-strided-scalar-backedge-control",
    "int_div_issue": "riscv-saturn-int-div-issue-cost",
    "int_div_element": "riscv-saturn-int-div-element-cost",
    "int_alu_issue": "riscv-saturn-int-alu-issue-cost",
    "int_alu_group": "riscv-saturn-int-alu-group-cost",
    "int_mul_issue": "riscv-saturn-int-mul-issue-cost",
    "int_mul_group": "riscv-saturn-int-mul-group-cost",
    "cost_vlen_bits": "riscv-saturn-cost-vlen-bits",
    "cost_dlen_bits": "riscv-saturn-cost-dlen-bits",
}
for name, unit in (("add", "group"), ("mul", "group"), ("fma", "group"),
                    ("div", "element"), ("sqrt", "element"),
                    ("compare", "group"), ("convert", "group")):
    PARAMS[f"fp_{name}_issue"] = f"riscv-saturn-fp-{name}-issue-cost"
    PARAMS[f"fp_{name}_{unit}"] = f"riscv-saturn-fp-{name}-{unit}-cost"
LEGACY_PARAMS = set(PARAMS) - {
    "contiguous_load_beat_service", "contiguous_store_beat_service",
    "direct_strided_load_entry"
}


def validate(value: object) -> dict:
    expected_top = {"schema", "profile_id", "target_tune", "status", "coefficients", "profile_rationale"}
    if not isinstance(value, dict) or set(value) != expected_top:
        raise ValueError("profile must contain exactly the six documented top-level fields")
    if value["schema"] != SCHEMA or value["target_tune"] != TUNE:
        raise ValueError("unsupported profile schema or target tune")
    if not isinstance(value["profile_id"], str) or not re.fullmatch(r"[a-z0-9][a-z0-9._-]{0,63}", value["profile_id"]):
        raise ValueError("profile_id must be a lowercase slug")
    coefficients = value["coefficients"]
    if not isinstance(coefficients, dict):
        raise ValueError("coefficients must be an object")
    if set(coefficients) == LEGACY_PARAMS:
        # Preserve immutable historical V2 profile files. New controls are
        # absent from those files and receive their documented neutral default.
        coefficients = dict(coefficients)
        coefficients["contiguous_load_beat_service"] = 0
        coefficients["contiguous_store_beat_service"] = 0
        value = copy.deepcopy(value)
        value["coefficients"] = coefficients
    elif set(coefficients) == set(PARAMS) - {"direct_strided_load_entry"}:
        # Preserve compatibility with older compilers that do not accept the
        # optional load-specific parameter; they retain the shared entry cost.
        pass
    elif set(coefficients) != set(PARAMS):
        raise ValueError("coefficients must use a supported frozen V2 set or the complete candidate set")
    for name, coefficient in coefficients.items():
        if type(coefficient) is not int:
            raise ValueError(f"{name} must be an integer")
        if name == "cost_vlen_bits":
            if not 0 <= coefficient <= 4096:
                raise ValueError("cost_vlen_bits must be zero or 1..4096")
        elif name in ("cost_dlen_bits", "contiguous_beat_bits"):
            if not 64 <= coefficient <= 1024:
                raise ValueError(f"{name} must be 64..1024")
        elif not 0 <= coefficient <= 64:
            raise ValueError(f"{name} must be 0..64 GCC cost units")
    for direction in ("load", "store"):
        if (coefficients[f"contiguous_{direction}_extra_beat"]
                and coefficients[f"contiguous_{direction}_beat_service"]):
            raise ValueError(
                f"contiguous {direction} legacy extra-beat and full-beat service "
                "terms are mutually exclusive")
    return copy.deepcopy(value)


def load(path: str | Path) -> dict:
    return validate(json.loads(Path(path).read_text()))


def apply_ablation(profile: dict, ablations_path: str | Path, name: str) -> dict:
    result = validate(profile)
    ablations = json.loads(Path(ablations_path).read_text())
    if ablations.get("schema") not in (
            "saturn-gcc-comprehensive-ablation-set-v1",
            "saturn-gcc-comprehensive-ablation-set-v2"):
        raise ValueError("unsupported ablation schema")
    changes = ablations.get("ablations", {}).get(name)
    if not isinstance(changes, dict):
        raise ValueError(f"unknown ablation: {name}")
    for key, value in changes.items():
        if key not in PARAMS:
            raise ValueError(f"ablation references unknown component: {key}")
        result["coefficients"][key] = value
    return validate(result)


def gcc_args(profile: dict, tune: str) -> list[str]:
    profile = validate(profile)
    if tune != TUNE:
        raise ValueError(f"V2 profile requires -mtune={TUNE}")
    return [f"--param={PARAMS[name]}={value}"
            for name, value in profile["coefficients"].items()]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", type=Path)
    parser.add_argument("--tune", required=True)
    parser.add_argument("--ablation", help="named ablation in ablation-profiles.json")
    args = parser.parse_args()
    profile = load(args.profile)
    if args.ablation:
        profile = apply_ablation(profile, args.profile.with_name("ablation-profiles.json"), args.ablation)
    print(" ".join(gcc_args(profile, args.tune)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
