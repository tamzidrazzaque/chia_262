#!/usr/bin/env python3
"""Partition a verified full i009 bundle into the six checked-in batch contracts."""

import argparse
import json
import shutil
from pathlib import Path

from examples.rocket_cost_model.microbench.generic_c_lane_v1 import adapter


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", type=Path, required=True,
                        help="verified full 22-case Integrated i009 bundle")
    parser.add_argument("--output-dir", type=Path, required=True,
                        help="new directory for all six immutable batch bundles")
    args = parser.parse_args()

    source = args.bundle.resolve(strict=True)
    full = adapter.verify_bundle(source)
    if full["workload_id"] != "integrated-campaign-i009-22case-v1":
        raise SystemExit("input bundle is not the fixed full i009 campaign")
    full_manifest = adapter.fixed_manifest(full["workload_id"])
    output = args.output_dir.resolve()
    if output.exists():
        raise SystemExit("output directory already exists; refusing to overwrite it")

    outputs = []
    for workload_id in sorted(adapter.INTEGRATED_CAMPAIGN_WORKLOADS):
        if "-batch-" not in workload_id:
            continue
        manifest = adapter.fixed_manifest(workload_id)
        destination = output / workload_id
        destination.mkdir(parents=True)
        shutil.copyfile(adapter.MANIFEST_PATHS[workload_id], destination / "manifest.json")
        for variant in manifest["variants"].values():
            relative = variant["path"]
            (destination / relative).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source / relative, destination / relative)
        adapter.verify_bundle(destination)
        outputs.append({"workload_id": workload_id,
                        "bundle": str(destination),
                        "manifest_sha256": adapter.sha256(destination / "manifest.json"),
                        "files": len(adapter.regular_tree(destination))})

    case_ids = [case for row in outputs
                for case in adapter.fixed_manifest(row["workload_id"])
                ["correctness"]["expected_case_ids"]]
    full_case_ids = full_manifest["correctness"]["expected_case_ids"]
    if len(case_ids) != len(set(case_ids)) or set(case_ids) != set(full_case_ids):
        shutil.rmtree(output)
        raise SystemExit("batch contracts do not partition the fixed 22-case suite")
    print(json.dumps({"source_bundle_sha256": adapter.sha256(source / "manifest.json"),
                      "batches": outputs}, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
