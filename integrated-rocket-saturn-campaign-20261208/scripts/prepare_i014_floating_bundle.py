#!/usr/bin/env python3
"""Build the profile-bound i014 floating batch bundle from screened local ELFs."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parent
sys.path.insert(0, str(REPO))
from examples.rocket_cost_model.microbench.generic_c_lane_v1 import adapter

PROFILE = ROOT / "profiles/integrated-i014-fp8-storebeat2-v1.json"
SCREEN = ROOT / "iterations/iteration-014-chia-fp-store-service"
CONTRACT = REPO / "examples/rocket_cost_model/microbench/generic_c_lane_v1" \
    / "integrated-campaign-i014-batch-floating-v1.json"
OLD_PROFILE = "integrated-rocket-saturn-campaign-20261208/profiles/" \
    "integrated-memory-joint-entry16-load2-store0-v1.json"
NEW_PROFILE = "integrated-rocket-saturn-campaign-20261208/profiles/" \
    "integrated-i014-fp8-storebeat2-v1.json"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def source_for(name: str, role: str, kind: str, cases: list[str]) -> Path:
    if kind == "counter-scale":
        return SCREEN / "timed-build/counter_scale/program"
    if kind != "portable" or len(cases) != 1:
        raise ValueError(f"unexpected i014 floating variant: {name}")
    return SCREEN / "timed-build" / cases[0] / role / "program"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    profile_hash = digest(PROFILE)
    manifest = json.loads(json.dumps(adapter.fixed_manifest(
        "integrated-campaign-i009-batch-floating-v1")))
    manifest["workload_id"] = "integrated-campaign-i014-batch-floating-v1"
    campaign = manifest["campaign"]
    campaign.update({
        "profile_id": "rocket-saturn-integrated-i014-fp8-storebeat2-v1",
        "profile_sha256": profile_hash,
        "integrated_xgcc_sha256": "0b9f9f6096c215a0c30a75110c127731a8abff9d86900d10e84c05adea3df4e8",
        "integrated_cc1_sha256": "e2d6861bd5d0951ea0fa11da06c1de08b5cd3c8cc1a439f1247a66400836c373",
        "compiler_revision": "GCC 15.1.0 Saturn Integrated V2 source 1b306039ac49f8ad91ca71d3de3150a3c9fa792a",
        "compiler_profile": NEW_PROFILE,
    })
    source = manifest["source"]
    source["profile_path"] = NEW_PROFILE
    source["profile_sha256"] = profile_hash
    source["source_files"].pop(OLD_PROFILE)
    source["source_files"][NEW_PROFILE] = profile_hash
    for case in campaign["cases"]:
        case["status"] = "QEMU full-array correctness passed with i014 and stock; target measurement pending"
        case["generated_code_changed"] = case["id"] == "fp32_div_n257"
    output = args.out.resolve()
    if output.exists():
        raise SystemExit("output exists; choose a new directory")
    output.mkdir(parents=True)
    for name, variant in manifest["variants"].items():
        binary = source_for(name, variant["role"], variant["kind"],
                            variant.get("suite_cases", []))
        if not binary.is_file():
            raise SystemExit(f"missing screened ELF: {binary}")
        variant["elf_sha256"] = digest(binary)
        destination = output / variant["path"]
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(binary, destination)
    CONTRACT.write_text(json.dumps(manifest, indent=2) + "\n")
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    result = adapter.verify_bundle(output)
    print(json.dumps({"workload_id": result["workload_id"],
                      "manifest_sha256": result["manifest_sha256"],
                      "case_count": manifest["correctness"]["expected_case_count"],
                      "bundle": str(output)}, indent=2))


if __name__ == "__main__":
    main()
