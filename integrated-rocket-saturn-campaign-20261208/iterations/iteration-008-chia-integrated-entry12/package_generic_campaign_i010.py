#!/usr/bin/env python3
"""Create the exact, hash-pinned generic-C intake for Integrated iteration 009."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil

CAMPAIGN = Path(__file__).resolve().parents[2]
REPO = CAMPAIGN.parents[0]
LANE = REPO / "examples/rocket_cost_model/microbench/generic_c_lane_v1"
SUITE_PATH = CAMPAIGN / "benchmark-suite-v1.json"
PROFILE = CAMPAIGN / "iterations/iteration-008-chia-integrated-entry12/candidate-profile.json"
WORKLOAD = "integrated-campaign-i010-entry12-22case-v1"
STOCK_GCC = Path("/home/eecs/trazzaque/spec2017-research/toolchain/bin/riscv64-unknown-linux-gnu-gcc")
XGCC = Path("/scratch/trazzaque/Corey/comprehensive-v2-beat-service-build-20261207/gcc/xgcc")
LIBGCC = Path("/home/eecs/trazzaque/spec2017-research/toolchain/lib/gcc/riscv64-unknown-linux-gnu/15.1.0")


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def counter_checksum(iterations: int) -> str:
    mask = (1 << 64) - 1
    value = 0x9e3779b97f4a7c15
    for i in range(iterations):
        value = (((value ^ ((i + 0x517cc1b727220a95) & mask))
                  * 0x100000001b3) + (value >> 17)) & mask
    return f"{value:016x}"


def add_variant(bundle: Path, variants: dict, name: str, source: Path,
                role: str, **metadata) -> None:
    relative = f"programs/{name}/program"
    destination = bundle / relative
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, destination)
    os.chmod(destination, 0o500)
    variants[name] = {"path": relative, "elf_sha256": sha(destination),
                      "role": role, **metadata}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--timed", type=Path, required=True)
    parser.add_argument("--strided", type=Path, required=True)
    parser.add_argument("--tsvc", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True,
                        help="new bundle directory; the fixed manifest is written beside it")
    args = parser.parse_args()
    timed, strided, tsvc, bundle = map(Path.resolve,
                                      (args.timed, args.strided, args.tsvc, args.out))
    if bundle.exists():
        raise SystemExit("bundle output already exists")
    bundle.mkdir(parents=True)
    suite = json.loads(SUITE_PATH.read_text())
    profile_sha = sha(PROFILE)
    variants: dict[str, dict] = {}
    tsvc_hashes = {}

    divrem = {"divrem_bundle_positive_n12": 12,
              "divrem_bundle_wide_n24": 24,
              "divrem_bundle_fullwidth_n64": 64,
              "divrem_bundle_smalldivisor_n128": 128}
    divrem_build = json.loads((timed / "build-report.json").read_text())
    for case, n in divrem.items():
        for role in ("stock", "integrated"):
            name = f"{role}_divrem_n{n}"
            add_variant(bundle, variants, name,
                        timed / f"divrem_n{n}/{role}/program", role,
                        kind="integer-divrem", suite_cases=[case], trip_count=n,
                        calls_per_sample=256)

    portable_names = {
        "fp32_div_n257": ("fp32_div_n257", 1, 257),
        "fp32_mul_add_n257": ("fp32_mul_add_n257", 2, 257),
        "fp32_reduction_n64": ("fp32_reduction_n64", 3, 64),
        "fp32_reduction_n256": ("fp32_reduction_n256", 3, 256),
        "contiguous_add_store_n32": ("contiguous_add_store_n32", 4, 32),
        "indexed_gather_add_n64": ("indexed_gather_add_n64", 5, 64),
        "segmented_pair_store_n128": ("segmented_pair_store_n128", 6, 128),
    }
    for suite_case, (build_case, case_id, n) in portable_names.items():
        for role in ("stock", "integrated"):
            name = f"{role}_{build_case}"
            add_variant(bundle, variants, name, timed / f"{build_case}/{role}/program",
                        role, kind="portable", suite_cases=[suite_case],
                        case_id=case_id, trip_count=n, calls_per_sample=1024)

    strided_report = json.loads((strided / "screen-results.json").read_text())
    strided_defs = {
        "entry": {"stride176_store_n24": "direct_store_n24",
                  "stride176_readwrite_n24": "rw176_n24"},
        "generalization": {"stride64_load_n16": "stride64-one-n16",
                           "stride512_load_n16": "stride512-one-n16",
                           "stride64_two-stream_n16": "stride64-two-n16"},
    }
    for family, mappings in strided_defs.items():
        protocol_cases = (["direct_store_n24", "direct_store_n48",
                           "rw176_n24", "rw176_n48"] if family == "entry" else
                          ["stride64-one-n8", "stride64-one-n16", "stride64-one-n32",
                           "stride512-one-n8", "stride512-one-n16", "stride512-one-n32",
                           "stride64-two-n8", "stride64-two-n16", "stride64-two-n32"])
        for role in ("stock", "integrated"):
            name = f"{role}_strided_{family}"
            build_role = "candidate" if role == "integrated" else role
            add_variant(bundle, variants, name, strided / f"{family}/{build_role}/program",
                        role, kind="strided", suite_cases=mappings,
                        expected_strided_rows=20 if family == "entry" else 45,
                        strided_family=family, expected_protocol_cases=protocol_cases)

    for kernel in ("s000", "s111", "s112", "s122", "s2102", "s31111"):
        case = f"tsvc_{kernel}_original"
        oracle = None
        for role in ("stock", "integrated"):
            build_role = role
            binary_dir = tsvc / case / build_role
            output = (binary_dir / "qemu.stdout").read_text()
            if kernel == "s31111":
                match = re.search(r"TSVC_ORIGINAL_RESULT\|kernel=s31111\|cycles=[0-9]+"
                                  r"\|actual=(0x[0-9a-f.]+p[+-][0-9]+)"
                                  r"\|expected=(0x[0-9a-f.]+p[+-][0-9]+)"
                                  r"\|input_fnv=([0-9a-f]{16})\|mismatches=0", output)
                if not match:
                    raise SystemExit(f"TSVC {kernel}/{role} oracle record is malformed")
                current_oracle = {"actual": match.group(1), "expected": match.group(2),
                                  "input_fnv1a64": match.group(3)}
                if oracle is None:
                    oracle = current_oracle
                elif oracle != current_oracle:
                    raise SystemExit(f"TSVC {kernel} roles disagree on reduction result")
            else:
                match = re.search(rf"TSVC_ORIGINAL_RESULT\|kernel={kernel}\|cycles=[0-9]+"
                                  r"\|actual_fnv=([0-9a-f]{16})\|expected_fnv=([0-9a-f]{16})"
                                  r"\|mismatches=0", output)
                if not match or match.group(1) != match.group(2):
                    raise SystemExit(f"TSVC {kernel}/{role} oracle record is malformed")
                if oracle is None:
                    oracle = match.group(1)
                elif oracle != match.group(1):
                    raise SystemExit(f"TSVC {kernel} roles disagree on full-array checksum")
            name = f"{role}_{case}"
            metadata = ({"expected_reduction": oracle} if kernel == "s31111"
                        else {"expected_fnv1a64": oracle})
            add_variant(bundle, variants, name, binary_dir / "program", role,
                        kind="tsvc-original", suite_cases=[case], kernel=kernel, **metadata)
        tsvc_hashes[case] = oracle

    gate_path = timed / "counter_scale/program"
    gate_sha = sha(gate_path)
    for name in ("counter_scale_start", "counter_scale_end"):
        add_variant(bundle, variants, name, gate_path, "gate",
                    kind="counter-scale", suite_cases=[],
                    expected_scale_checksums={str(n): counter_checksum(n)
                                              for n in (262144, 524288, 1048576)})

    if len(suite["cases"]) != 22:
        raise SystemExit("the checked-in campaign suite is no longer exactly 22 cases")
    covered = {case for variant in variants.values() for case in variant["suite_cases"]}
    expected_cases = {case["id"] for case in suite["cases"]}
    if covered != expected_cases:
        raise SystemExit(f"fixed bundle case coverage differs: missing={expected_cases-covered}; "
                         f"extra={covered-expected_cases}")

    # Each sample reverses every matched role pair and alternates case order.
    pairs = []
    seen_pairs = set()
    for case in suite["cases"]:
        case_id = case["id"]
        pair = [name for name, variant in variants.items()
                if case_id in variant["suite_cases"]]
        if len(pair) != 2 or {variants[name]["role"] for name in pair} != {"stock", "integrated"}:
            raise SystemExit(f"case {case_id} is not covered by one matched two-role pair")
        pair = sorted(pair, key=lambda name: 0 if variants[name]["role"] == "stock" else 1)
        key = tuple(pair)
        if key not in seen_pairs:
            seen_pairs.add(key)
            pairs.append(pair)
    role_orders = {}
    for sample in range(5):
        sequence = list(reversed(pairs)) if sample % 2 else pairs
        order = []
        for pair in sequence:
            if sample % 2:
                pair = list(reversed(pair))
            order.extend(pair)
        role_orders[str(sample)] = ["counter_scale_start", *order,
                                    "counter_scale_end"]

    codegen_changed = {
        "divrem_bundle_positive_n12": True,
        "divrem_bundle_wide_n24": True,
        "divrem_bundle_fullwidth_n64": True,
        "divrem_bundle_smalldivisor_n128": True,
        "stride176_store_n24": True,
        "stride176_readwrite_n24": True,
        "stride64_load_n16": True,
        "stride512_load_n16": True,
        "stride64_two-stream_n16": True,
        "tsvc_s000_original": False,
        "tsvc_s111_original": False,
        "tsvc_s112_original": False,
        "tsvc_s122_original": False,
        "tsvc_s2102_original": True,
        "tsvc_s31111_original": False,
        "fp32_div_n257": False,
        "fp32_mul_add_n257": False,
        "fp32_reduction_n64": False,
        "fp32_mul_add_n257": False,
        "fp32_reduction_n256": False,
        "contiguous_add_store_n32": False,
        "indexed_gather_add_n64": False,
        "segmented_pair_store_n128": False,
    }
    # Keep the established 22-entry suite identifiers and move the extra
    # floating-point case above into its prescribed original row only.
    case_records = []
    for case in suite["cases"]:
        record = dict(case)
        record["generated_code_changed"] = codegen_changed[case["id"]]
        case_records.append(record)
    manifest = {
        "schema": "saturn-generic-c-bundle-v1",
        "workload_id": WORKLOAD,
        "target": {"arch": "rv64gcv_zvbb_zvl256b", "abi": "lp64d",
                   "vlen_bits": 256, "dlen_bits": 128,
                   "agfi": suite["target"]["agfi"],
                   "driver_sha256": suite["target"]["driver_sha256"]},
        "campaign": {"suite_id": suite["suite_id"],
                     "profile_id": json.loads(PROFILE.read_text())["profile_id"],
                     "profile_sha256": profile_sha,
                     "stock_gcc_sha256": sha(STOCK_GCC),
                     "integrated_xgcc_sha256": sha(XGCC),
                     "integrated_cc1_sha256": sha(XGCC.parent / "cc1"),
                     "compiler_revision": "GCC 15.1.0 Integrated V2-capable build",
                     "compiler_profile": str(PROFILE.relative_to(REPO)),
                     "common_compile_flags": suite["common_compile_flags"],
                     "cases": case_records},
        "source": {"suite_path": str(SUITE_PATH.relative_to(REPO)),
                   "suite_sha256": sha(SUITE_PATH),
                   "profile_path": str(PROFILE.relative_to(REPO)),
                   "profile_sha256": profile_sha,
                   "source_files": {
                       str(path.relative_to(REPO)): sha(path)
                       for path in [
                           SUITE_PATH, PROFILE,
                           CAMPAIGN / "benchmarks/portable_kernels.c",
                           CAMPAIGN / "scripts/timed_benchmark_wrapper.h",
                           CAMPAIGN / "scripts/timed_divrem_wrapper.c",
                           CAMPAIGN / "scripts/timed_portable_wrapper.c",
                           CAMPAIGN / "scripts/counter_scale_gate.c",
                           CAMPAIGN / "scripts/build_timed_screens.py",
                           CAMPAIGN / "scripts/build_tsvc_campaign.py",
                           CAMPAIGN / "scripts/screen_strided_suite.py",
                           CAMPAIGN / "scripts/package_generic_campaign.py",
                           REPO / "examples/rocket_cost_model/microbench/compiler_kernels_c/direct_strided_entry_holdout_v1/bench.c",
                           REPO / "examples/rocket_cost_model/microbench/compiler_kernels_c/direct_strided_entry_holdout_v1/kernels.c",
                           REPO / "examples/rocket_cost_model/microbench/compiler_kernels_c/direct_strided_generalization_v1/bench.c",
                           REPO / "examples/rocket_cost_model/microbench/compiler_kernels_c/direct_strided_generalization_v1/kernels.c",
                           REPO / "examples/rocket_cost_model/microbench/integer_divrem_cost_v1/bench.c",
                       ] + [path for kernel in ("s000", "s111", "s112", "s122", "s2102", "s31111")
                            for path in (REPO / "examples/rocket_cost_model/microbench/compiler_kernels_c"
                                         / f"tsvc_original_{kernel}_v1").iterdir()
                            if path.is_file()]}
        },
        "measurement": {"sample_count": 5,
                        "role_order_by_sample": role_orders,
                        "strided_calls": 128,
                        "counter_scale": {"iterations": [262144, 524288, 1048576],
                                          "expected_checksums": {
                                              str(n): counter_checksum(n)
                                              for n in (262144, 524288, 1048576)},
                                          "ratio2_min": 1.90, "ratio2_max": 2.15,
                                          "ratio4_min": 3.70, "ratio4_max": 4.35,
                                          "must_pass_before_and_after_suite": True},
                        "raw_cycles_primary": True,
                        "control_subtraction_diagnostic_only": True,
                        "hardware_cycle_semantics_verified": False,
                        "timing_valid_for_final_claim": False,
                        "cycle_basis": "pinned Rocket rdcycle source semantics plus both target known-work gates",
                        "independent_clock_trace": False,
                        "balanced_pairs": [case["id"] for case in suite["cases"]],
                        "claim_requires": ["fresh worker admission", "counter scaling gates",
                                           "correctness pass", "clean completion",
                                           "matched repeated measurements"]},
        "correctness": {"expected_case_ids": [case["id"] for case in suite["cases"]],
                        "expected_case_count": 22,
                        "expected_role_count": len(variants)},
        "runner_contract": {"fresh_process_per_variant": True,
                            "commands": {name: [] for name in variants},
                            "clean_shutdown_required": True},
        "variants": variants,
    }
    fixed_path = LANE / f"{WORKLOAD}.json"
    fixed_path.write_text(json.dumps(manifest, indent=2) + "\n")
    (bundle / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps({"manifest": str(fixed_path), "bundle": str(bundle),
                      "case_count": len(case_records), "variant_count": len(variants),
                      "profile_sha256": profile_sha}, indent=2))


if __name__ == "__main__":
    main()
