"""Fail-closed intake, staging and offline collection for reduction-cycle-v1.

This is deliberately separate from the SPEC bundle adapter.  It has no
dispatcher and never calls FireMarshal; ``stage`` only writes a reviewed
FireMarshal descriptor and guarded native-manager adapter for later review.
"""

from __future__ import annotations

import ast
import csv
from contextlib import contextmanager
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shlex
import shutil
import stat
import struct
import subprocess
import tempfile
import time
import uuid

import yaml

from examples.rocket_cost_model.saturn_spec.bundle import AGFI, DRIVER_SHA, read_json
from examples.rocket_cost_model.saturn_spec.platform import REMOTE_CHECK, SDK, verify_platform
from examples.rocket_cost_model.saturn_spec.source_status import (
    RETAINED_GENERIC_WORKLOAD, RETAINED_CONSUMED_GENERIC_STAGE_IDS,
    TSVC_RETRY_PRIOR_STAGE_IDS, TSVC_ACTIVE_STAGE_IDS,
)
from examples.rocket_cost_model.rvv_gate.validate import validate as validate_probe


HERE = Path(__file__).resolve().parent
MANIFEST_PATHS = {
    "reduction-cycle-v1": HERE / "reduction-cycle-v1.json",
    "reduction-cycle-v2": HERE / "reduction-cycle-v2.json",
    "memory-stride176-cycle-v1": HERE / "memory-stride176-cycle-v1.json",
    "memory-stride176-smoke-v1": HERE / "memory-stride176-smoke-v1.json",
    "direct-strided-boundary-v1": HERE / "direct-strided-boundary-v1.json",
    "direct-strided-generalization-v1": HERE / "direct-strided-generalization-v1.json",
    "direct-strided-shorttrip-request-v1": HERE / "direct-strided-shorttrip-request-v1.json",
    "direct-strided-request-n24-v1": HERE / "direct-strided-request-n24-v1.json",
    "direct-strided-entry-v1": HERE / "direct-strided-entry-v1.json",
    "direct-strided-entry-holdout-v1": HERE / "direct-strided-entry-holdout-v1.json",
    "comprehensive-v2-direct-strided-load-request-v1": (
        HERE / "comprehensive-v2-direct-strided-load-request-v1.json"),
    "direct-strided-entry16-eval-v1": HERE / "direct-strided-entry16-eval-v1.json",
    "arithmetic-autovec-boundary-cycle-v2": HERE / "arithmetic-autovec-boundary-cycle-v2.json",
    "s114-bounded-cycle-v1": HERE / "s114-bounded-cycle-v1.json",
    "s114-sequence-isolation-v1": HERE / "s114-sequence-isolation-v1.json",
    "s114-tail-sweep-v1": HERE / "s114-tail-sweep-v1.json",
    "s114-tail-sweep-v2": HERE / "s114-tail-sweep-v2.json",
    "s114-tail-sweep-v3": HERE / "s114-tail-sweep-v3.json",
    "integer-divrem-cost-sensitivity-v1": HERE / "integer-divrem-cost-sensitivity-v1.json",
    "integer-divrem-cost-sensitivity-v2": HERE / "integer-divrem-cost-sensitivity-v2.json",
    "integer-divrem-cost-sensitivity-n64-v1": HERE / "integer-divrem-cost-sensitivity-n64-v1.json",
    "integer-divrem-element3-n12-v1": HERE / "integer-divrem-element3-n12-v1.json",
    "integer-divrem-element4-n12-v1": HERE / "integer-divrem-element4-n12-v1.json",
    "integer-divrem-stock-integrated-n12-v1": HERE / "integer-divrem-stock-integrated-n12-v1.json",
    "integer-divrem-stock-numerical-integrated-v2-n12-v1": HERE / "integer-divrem-stock-numerical-integrated-v2-n12-v1.json",
    "integer-divrem-stock-numerical-integrated-v2-n12-capture-v1": HERE / "integer-divrem-stock-numerical-integrated-v2-n12-capture-v1.json",
    "integer-divrem-stock-numerical-integrated-v2-n12-poster-v1": HERE / "integer-divrem-stock-numerical-integrated-v2-n12-poster-v1.json",
    "integer-divrem-stock-numerical-integrated-v2-n12-poster-v2": HERE / "integer-divrem-stock-numerical-integrated-v2-n12-poster-v2.json",
    "tracerv-transport-smoke-v1": HERE / "tracerv-transport-smoke-v1.json",
    "tsvc-original-s000-v1": HERE / "tsvc-original-s000-v1.json",
    "tsvc-original-s111-v1": HERE / "tsvc-original-s111-v1.json",
    "tsvc-original-s112-v1": HERE / "tsvc-original-s112-v1.json",
    "tsvc-original-s122-v1": HERE / "tsvc-original-s122-v1.json",
    "tsvc-original-s122-mismatch-detail-v1": HERE / "tsvc-original-s122-mismatch-detail-v1.json",
    "tsvc-original-s2102-v1": HERE / "tsvc-original-s2102-v1.json",
    "tsvc-original-s2102-store-split-v1": HERE / "tsvc-original-s2102-store-split-v1.json",
    "tsvc-original-s2102-store-split-reverse-v1": HERE / "tsvc-original-s2102-store-split-reverse-v1.json",
    "tsvc-original-s2102-scale-v1": HERE / "tsvc-original-s2102-scale-v1.json",
    "tsvc-original-s2102-scale-reverse-v1": HERE / "tsvc-original-s2102-scale-reverse-v1.json",
    "tsvc-original-s2102-scalar-iv-boundary-v1": HERE / "tsvc-original-s2102-scalar-iv-boundary-v1.json",
    "tsvc-original-s31111-v1": HERE / "tsvc-original-s31111-v1.json",
    "tsvc-original-portable-batch-v1": HERE / "tsvc-original-portable-batch-v1.json",
    "tsvc-original-portable-batch-v2": HERE / "tsvc-original-portable-batch-v2.json",
    "comprehensive-v2-mixed-cycle-v1": HERE / "comprehensive-v2-mixed-cycle-v1.json",
    "comprehensive-structural-v2-threeway-cycle-v1": HERE / "comprehensive-structural-v2-threeway-cycle-v1.json",
    "comprehensive-v2-strided-memory-interaction-v1": (
        HERE / "comprehensive-v2-strided-memory-interaction-v1.json"),
    "tsvc2-portable-s000-v1": HERE / "tsvc2-portable-s000-v1.json",
    "tsvc-s114-direct-strided-cycle-v1": HERE / "tsvc-s114-direct-strided-cycle-v1.json",
    "tsvc-validation-batch-v1": HERE / "tsvc-validation-batch-v1.json",
    "tsvc-s116-cycle-v1": HERE / "tsvc-s116-cycle-v1.json",
    "tsvc-s2102-cycle-v1": HERE / "tsvc-s2102-cycle-v1.json",
    "tsvc-s31111-cycle-v1": HERE / "tsvc-s31111-cycle-v1.json",
    "integrated-campaign-i009-22case-v1": HERE / "integrated-campaign-i009-22case-v1.json",
    "integrated-campaign-i009-batch-divrem-v1": HERE / "integrated-campaign-i009-batch-divrem-v1.json",
    "integrated-campaign-i009-batch-tsvc-a-v1": HERE / "integrated-campaign-i009-batch-tsvc-a-v1.json",
    "integrated-campaign-i009-batch-tsvc-b-v1": HERE / "integrated-campaign-i009-batch-tsvc-b-v1.json",
    "integrated-campaign-i009-batch-floating-v1": HERE / "integrated-campaign-i009-batch-floating-v1.json",
    "integrated-campaign-i009-batch-strided-v1": HERE / "integrated-campaign-i009-batch-strided-v1.json",
    "integrated-campaign-i009-batch-memory-v1": HERE / "integrated-campaign-i009-batch-memory-v1.json",
    "integrated-campaign-i009-retry-tsvc-s112-v1": HERE / "integrated-campaign-i009-retry-tsvc-s112-v1.json",
    "integrated-campaign-i010-entry12-batch-strided-v1": HERE / "integrated-campaign-i010-entry12-batch-strided-v1.json",
    "integrated-campaign-i014-batch-floating-v1": HERE / "integrated-campaign-i014-batch-floating-v1.json",
}
INTEGRATED_CAMPAIGN_WORKLOADS = {
    name for name in MANIFEST_PATHS
    if name.startswith(("integrated-campaign-i009-", "integrated-campaign-i010-",
                        "integrated-campaign-i014-"))
}
ORIGINAL_PORTABLE_TSVC_WORKLOADS = {
    "tsvc-original-s000-v1", "tsvc-original-s111-v1",
    "tsvc-original-s112-v1", "tsvc-original-s122-v1",
    "tsvc-original-s122-mismatch-detail-v1", "tsvc-original-s2102-v1",
    "tsvc-original-s2102-store-split-v1",
    "tsvc-original-s2102-store-split-reverse-v1", "tsvc-original-s2102-scale-v1",
    "tsvc-original-s2102-scale-reverse-v1", "tsvc-original-s2102-scalar-iv-boundary-v1"}
S2102_SCALE_WORKLOADS = {
    "tsvc-original-s2102-scale-v1", "tsvc-original-s2102-scale-reverse-v1",
    "tsvc-original-s2102-scalar-iv-boundary-v1"}
S2102_STORE_SPLIT_WORKLOADS = {
    "tsvc-original-s2102-store-split-v1", "tsvc-original-s2102-store-split-reverse-v1",
    "tsvc-original-s2102-scale-v1", "tsvc-original-s2102-scale-reverse-v1"}
ORIGINAL_PORTABLE_TSVC_REDUCTION_WORKLOADS = {"tsvc-original-s31111-v1"}
ORIGINAL_PORTABLE_TSVC_BATCH_WORKLOADS = {
    "tsvc-original-portable-batch-v1", "tsvc-original-portable-batch-v2"}
COMPREHENSIVE_V2_MIXED_WORKLOADS = {
    "comprehensive-v2-mixed-cycle-v1",
    "comprehensive-structural-v2-threeway-cycle-v1",
}
STRIDED_MEMORY_INTERACTION_WORKLOADS = {
    "comprehensive-v2-strided-memory-interaction-v1",
}
LOCKED_ROOTFS_TSVC_WORKLOADS = (
    ORIGINAL_PORTABLE_TSVC_WORKLOADS
    | ORIGINAL_PORTABLE_TSVC_REDUCTION_WORKLOADS
    | ORIGINAL_PORTABLE_TSVC_BATCH_WORKLOADS
)
LOCKED_ROOTFS_OVERLAY_WORKLOADS = frozenset({
    *LOCKED_ROOTFS_TSVC_WORKLOADS,
    # This fixed microbenchmark bundle uses the same generic-C runner and
    # overlay-only image contract. Keep the exception exact and manifest-bound.
    "direct-strided-shorttrip-request-v1",
    "direct-strided-request-n24-v1",
    # Fixed comprehensive V2 versus CHIA round20 load-request boundary pair;
    # only the named workload overlay may be constructed from the accepted base.
    "comprehensive-v2-direct-strided-load-request-v1",
    # This fixed DIV/REM N=12 pair uses the same leaf-only rootfs overlay
    # path; it must never inherit a base trigger/compiler build.
    "integer-divrem-element4-n12-v1",
    # Fixed N=12 stock/parent/Integrated-V1 comparison, leaf-only overlay.
    "integer-divrem-stock-integrated-n12-v1",
    # This fixed N=64 DIV/REM mode-crosswalk uses the admitted compiler and
    # existing target base; only a leaf workload overlay may be constructed.
    "integer-divrem-cost-sensitivity-n64-v1",
    # Fixed 22-case GCC auto-vectorization suite, two matched roles.
    "integrated-campaign-i009-22case-v1",
    *INTEGRATED_CAMPAIGN_WORKLOADS,
    # Exact mixed-model bundle; only the leaf workload overlay is allowed.
    "comprehensive-v2-mixed-cycle-v1",
    # Frozen stock/numerical/comprehensive-profile comparison over the same
    # changed-code mixed kernels, with V2 primary retained as a secondary ref.
    "comprehensive-structural-v2-threeway-cycle-v1",
    # Fixed four-role direct-strided load/store interaction screen.
    "comprehensive-v2-strided-memory-interaction-v1",
    # Fixed four-way N=12 stock/numerical/parent/integrated V2 comparison.
    "integer-divrem-stock-numerical-integrated-v2-n12-v1",
    # Same exact four-way comparison with role stdout mirrored to the UART so
    # target rows survive a guest filesystem/result-transfer failure.
    "integer-divrem-stock-numerical-integrated-v2-n12-capture-v1",
    # Poster-priority three-way comparison. Stock and Integrated V2 run first
    # so a later guest panic cannot prevent the primary comparison from ending.
    "integer-divrem-stock-numerical-integrated-v2-n12-poster-v1",
    # Independent poster repeat with a fixed reversed role order.
    "integer-divrem-stock-numerical-integrated-v2-n12-poster-v2",
})
WORKLOAD_ROOT = "/root/saturn-generic-c"
RUNNER_PATH = WORKLOAD_ROOT + "/run.sh"
WORKLOAD_ROOT = "/root/saturn-generic-c"
RUNNER_PATH = WORKLOAD_ROOT + "/run.sh"
SIM_PASS = re.compile(r"\*\*\* PASSED \*\*\* after ([0-9]+) cycles")
DIVREM_KERNELS = ("u32_div_single", "u32_rem_single", "u64_div_single", "u64_rem_single",
                  "u32_div_pair_independent", "u64_div_pair_independent",
                  "u32_div_chain", "u64_div_chain")
DIVREM_COLUMNS = ("kernel", "sample", "order", "iters", "raw_cycles",
                  "control_cycles", "adjusted_cycles")
REDUCTION_KERNELS = ("reduce_sum", "scalar_transfer_sum")
KERNELS = REDUCTION_KERNELS  # retained for callers of the v1 reduction contract
REDUCTION_COLUMNS = ("kernel", "trial", "repetitions", "raw_cycles", "control_cycles",
                     "adjusted_cycles", "raw_cycles_per_call", "adjusted_cycles_per_call")
CSV_COLUMNS = REDUCTION_COLUMNS  # retained for callers of the v1 reduction contract
S114_TAIL_SWEEP_WORKLOADS = {
    "s114-tail-sweep-v1", "s114-tail-sweep-v2", "s114-tail-sweep-v3"}
SHORTTRIP_DIRECT_STRIDED_WORKLOADS = {"direct-strided-shorttrip-request-v1"}
N24_DIRECT_STRIDED_WORKLOADS = {"direct-strided-request-n24-v1"}
DIVREM_N12_WORKLOADS = {
    "integer-divrem-element3-n12-v1", "integer-divrem-element4-n12-v1",
    "integer-divrem-stock-integrated-n12-v1"}
DIVREM_N12_WORKLOADS.add("integer-divrem-stock-numerical-integrated-v2-n12-v1")
DIVREM_N12_WORKLOADS.add("integer-divrem-stock-numerical-integrated-v2-n12-capture-v1")
DIVREM_N12_WORKLOADS.add("integer-divrem-stock-numerical-integrated-v2-n12-poster-v1")
DIVREM_N12_WORKLOADS.add("integer-divrem-stock-numerical-integrated-v2-n12-poster-v2")
DIVREM_V2_WORKLOADS = {
    "integer-divrem-cost-sensitivity-v2", "integer-divrem-cost-sensitivity-n64-v1"}
DIVREM_BALANCED_ROLE_WORKLOADS = {
    *DIVREM_N12_WORKLOADS, "integer-divrem-cost-sensitivity-n64-v1"}
DIVREM_SOURCE_BOUND_WORKLOADS = {
    *DIVREM_N12_WORKLOADS, "integer-divrem-cost-sensitivity-n64-v1"}


def _n12_comparison_summary(results: dict) -> dict:
    """Summarize N12 matched roles without assuming a two-role contract."""
    valid = [name for name, record in results.items() if record["timing_valid"]]
    return {
        "status": "complete" if len(valid) == len(results) else "partial",
        "roles_with_valid_timing": valid,
        "roles_without_valid_timing": [name for name in results if name not in valid],
        "comparison_usable": len(valid) >= 2,
        "expected_role_count": len(results),
        "rows_per_valid_role": (results[valid[0]]["row_count"] if valid else 0),
    }


def integrated_campaign_group_key(workload_id: str) -> str:
    """Build a result-group key from the actual integrated campaign batch."""
    prefix = "integrated-campaign-"
    if not isinstance(workload_id, str) or not workload_id.startswith(prefix):
        raise ValueError("not an integrated campaign workload")
    suffix = workload_id.removeprefix(prefix).removesuffix("-v1")
    return "integrated_campaign_" + suffix.replace("-batch-", "_").replace("-", "_")


def stage_workload_allowlist(workload_id: str, current_name: str | None = None,
                             prior_names: tuple[str, ...] = ()) -> list[str]:
    """Admit retained generic state and caller-audited prior/current stage IDs."""
    if workload_id not in MANIFEST_PATHS:
        raise ValueError("workload is not admitted by the generic C lane")
    if (not isinstance(prior_names, (tuple, list))
            or any(not isinstance(name, str) or not re.fullmatch(
                r"saturn-generic-c-[0-9a-f]{24}", name) for name in prior_names)):
        raise ValueError("prior generated workload IDs must be exact generic-C names")
    allowed = [RETAINED_GENERIC_WORKLOAD, *RETAINED_CONSUMED_GENERIC_STAGE_IDS,
               *TSVC_RETRY_PRIOR_STAGE_IDS, *prior_names,
               *TSVC_ACTIVE_STAGE_IDS]
    if current_name is not None:
        if not re.fullmatch(r"saturn-generic-c-[0-9a-f]{24}", current_name):
            raise ValueError("current stage ID is not a canonical generic workload name")
        allowed.append(current_name)
    return allowed


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def canonical(value: object) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"))


def stage_plan_sha256(plan: dict) -> str:
    """Hash the exact JSON serialization written by ``stage``."""
    payload = (json.dumps(plan, indent=2) + "\n").encode()
    return hashlib.sha256(payload).hexdigest()


def bind_native_manager_firesim_root(source: str, firesim_dir: str) -> str:
    """Bind the copied native manager to the exact admitted FireSim checkout.

    The accepted native adapter may use either a FIRESIM_DIR constant or a
    deploy-root ``Path`` assignment. Generic stage admission and descriptor
    installation use the pinned platform's ``chipyard_root/sims/firesim``.
    Recognize only those exact layouts, then rewrite only the root expression;
    an unfamiliar adapter fails before a stage directory is created. In the
    production path, verify_platform also requires the locked adapter hash.
    """
    root_line = 'FIRESIM_DIR = "/home/ray/firesim"'
    deploy_line = 'DEPLOY_DIR = f"{FIRESIM_DIR}/deploy"'
    if source.count(root_line) == 1 and source.count(deploy_line) == 1:
        return source.replace(root_line, "FIRESIM_DIR = " + repr(firesim_dir))

    try:
        tree = ast.parse(source)
    except SyntaxError as exc:
        raise ValueError("accepted native adapter FireSim root layout changed") from exc
    roots = []
    for node in ast.walk(tree):
        targets = node.targets if isinstance(node, ast.Assign) else (
            [node.target] if isinstance(node, ast.AnnAssign) else [])
        if any(isinstance(target, ast.Name) and target.id == "root"
               for target in targets):
            roots.append(node)
    if len(roots) != 1:
        raise ValueError("accepted native adapter FireSim root layout changed")
    node = roots[0]
    value = node.value
    if (not isinstance(node, ast.Assign) or len(node.targets) != 1
            or not isinstance(value, ast.Call)
            or not isinstance(value.func, ast.Name) or value.func.id != "Path"
            or len(value.args) != 1 or value.keywords
            or not isinstance(value.args[0], ast.Constant)
            or not isinstance(value.args[0].value, str)):
        raise ValueError("accepted native adapter FireSim root layout changed")
    original = Path(value.args[0].value)
    if original.parts[-3:] != ("sims", "firesim", "deploy"):
        raise ValueError("accepted native adapter FireSim root layout changed")
    lines = source.splitlines(keepends=True)
    line = lines[node.lineno - 1]
    if (node.lineno != node.end_lineno or node.col_offset != 0
            or line[node.end_col_offset:].strip()):
        raise ValueError("accepted native adapter FireSim root layout changed")
    newline = "\n" if line.endswith("\n") else ""
    lines[node.lineno - 1] = (
        "root = Path(" + repr(firesim_dir) + ") / 'deploy'" + newline)
    return "".join(lines)


def fixed_manifest(workload_id: str = "reduction-cycle-v1") -> dict:
    """Read one of the checked-in fixed contracts; callers cannot supply policy."""
    try:
        path = MANIFEST_PATHS[workload_id]
    except (KeyError, TypeError) as exc:
        raise ValueError("workload is not admitted by the generic C lane") from exc
    return read_json(path)


def _strict_json(path: Path) -> dict:
    def unique(pairs):
        value = {}
        for key, item in pairs:
            if key in value:
                raise ValueError("duplicate JSON key")
            value[key] = item
        return value

    value = json.loads(Path(path).read_text(), object_pairs_hook=unique)
    if not isinstance(value, dict):
        raise ValueError("expected a JSON object")
    return value


def regular_tree(root: Path) -> set[str]:
    root = Path(root)
    if root.is_symlink() or not root.is_dir():
        raise ValueError("bundle must be a real directory")
    if any(parent.is_symlink() for parent in root.absolute().parents):
        raise ValueError("bundle parent cannot be a symlink")
    names = set()
    for path in root.rglob("*"):
        mode = path.lstat().st_mode
        if stat.S_ISLNK(mode) or not (stat.S_ISDIR(mode) or stat.S_ISREG(mode)):
            raise ValueError("bundle contains a link or special file")
        if stat.S_ISREG(mode):
            if path.stat().st_nlink != 1:
                raise ValueError("bundle hard links are forbidden")
            names.add(path.relative_to(root).as_posix())
    return names


def validate_manifest(value: object) -> dict:
    if not isinstance(value, dict):
        raise ValueError("manifest differs from a fixed generic C contract")
    expected = fixed_manifest(value.get("workload_id"))
    if value != expected:
        raise ValueError("manifest differs from its fixed generic C contract")
    if value["target"]["agfi"] != AGFI or value["target"]["driver_sha256"] != DRIVER_SHA:
        raise ValueError("manifest target does not match the accepted Saturn platform")
    cycle_semantics_verified = value["measurement"].get(
        "hardware_cycle_semantics_verified",
        value["measurement"].get("cycle_semantics_independently_verified"))
    if cycle_semantics_verified is not False:
        raise ValueError("cycle semantics are not verified; manifest cannot claim otherwise")
    return value


def verify_bundle(bundle: Path) -> dict:
    """Verify the exact admitted ELF set and fixed manifest, without running them."""
    bundle = Path(bundle)
    names = regular_tree(bundle)
    raw_manifest = _strict_json(bundle / "manifest.json")
    manifest = validate_manifest(raw_manifest)
    expected_names = {"manifest.json", *(item["path"] for item in manifest["variants"].values())}
    if names != expected_names:
        raise ValueError("bundle members differ from the fixed ELF allowlist")
    if manifest["workload_id"] in INTEGRATED_CAMPAIGN_WORKLOADS:
        repo = HERE.parents[3]
        for relative, expected in manifest["source"]["source_files"].items():
            source = repo / relative
            _reject_symlink_components(source)
            if not source.is_file() or sha256(source) != expected:
                raise ValueError("integrated campaign source differs from fixed contract: "
                                 + relative)
    if manifest["workload_id"] == "tsvc-validation-batch-v1":
        patch = HERE.parents[3] / manifest["source"]["guest_progress_patch"]
        _reject_symlink_components(patch)
        if (not patch.is_file()
                or sha256(patch) != manifest["source"]["guest_progress_patch_sha256"]):
            raise ValueError("TSVC guest progress patch differs from fixed contract")
    if manifest["workload_id"] in DIVREM_SOURCE_BOUND_WORKLOADS:
        for field, key in (("kernel_source", "kernel_sha256"),
                           ("timed_harness", "timed_harness_sha256")):
            source = HERE.parents[3] / manifest["source"][field]
            _reject_symlink_components(source)
            if not source.is_file() or sha256(source) != manifest["source"][key]:
                raise ValueError("DIV/REM source differs from fixed contract: " + field)
    if manifest["workload_id"] in COMPREHENSIVE_V2_MIXED_WORKLOADS:
        repo = HERE.parents[3]
        source_root = repo / "examples/rocket_cost_model/microbench/compiler_kernels_c/comprehensive_v2_mixed_v1"
        for filename, expected in manifest["source"]["source_sha256"].items():
            source = source_root / filename
            _reject_symlink_components(source)
            if not source.is_file() or sha256(source) != expected:
                raise ValueError("mixed V2 source differs from fixed contract: " + filename)
        for relative, expected in manifest["source"]["profile_sha256"].items():
            profile = repo / relative
            _reject_symlink_components(profile)
            if not profile.is_file() or sha256(profile) != expected:
                raise ValueError("mixed V2 profile differs from fixed contract: " + relative)
    if manifest["workload_id"] == "tsvc2-portable-s000-v1":
        source_root = (HERE.parents[3] / "examples/rocket_cost_model/microbench"
                       / "compiler_kernels_c/tsvc2_portable_s000_v1")
        for field, filename in manifest["source"]["source_files"].items():
            source = source_root / filename
            _reject_symlink_components(source)
            if (not source.is_file()
                    or sha256(source) != manifest["source"]["source_sha256"][field]):
                raise ValueError("portable TSVC source differs from fixed contract: " + filename)
    if manifest["workload_id"] in ORIGINAL_PORTABLE_TSVC_WORKLOADS:
        kernel = manifest["dimensions"]["kernel"]
        if manifest["workload_id"] == "tsvc-original-s2102-scalar-iv-boundary-v1":
            source_directory = "tsvc_original_s2102_scalar_iv_boundary_v1"
        elif manifest["workload_id"] in S2102_SCALE_WORKLOADS:
            source_directory = "tsvc_original_s2102_scale_v1"
        else:
            source_directory = f"tsvc_original_{kernel}_v1"
        source_root = (HERE.parents[3] / "examples/rocket_cost_model/microbench"
                       / "compiler_kernels_c" / source_directory)
        for field, filename in manifest["source"]["source_files"].items():
            source = source_root / filename
            _reject_symlink_components(source)
            if (not source.is_file()
                    or sha256(source) != manifest["source"]["source_sha256"][field]):
                raise ValueError("original TSVC source differs from fixed contract: " + filename)
        if manifest["workload_id"] in S2102_STORE_SPLIT_WORKLOADS:
            repo = HERE.parents[3]
            candidate_root = (repo / "examples/rocket_cost_model/candidates"
                              / "saturn-direct-strided-store-request-v1")
            profile_root = (repo / "examples/rocket_cost_model/candidates"
                            / "saturn-memory-cost-profile-v1")
            checked = (
                (candidate_root / "store-request-v1.patch",
                 manifest["build"]["patch_sha256"]),
                (profile_root / "profile-v2-parent.json",
                 manifest["build"]["profiles"]["parent"]["sha256"]),
                (profile_root / "profile-v2-store-request0.json",
                 manifest["build"]["profiles"]["store_request0"]["sha256"]),
            )
            for path, expected in checked:
                _reject_symlink_components(path)
                if not path.is_file() or sha256(path) != expected:
                    raise ValueError("s2102 store-split model artifact differs from fixed contract")
        if manifest["workload_id"] == "tsvc-original-s2102-scalar-iv-boundary-v1":
            repo = HERE.parents[3]
            characterization = (repo / "examples/rocket_cost_model/hardware_review"
                                / "characterization/chia-loop-control-balanced-20261206")
            provenance = characterization / "gcc-source-provenance-round19.json"
            patch = characterization / "loop-control-ablation.patch"
            for path, expected in (
                    (provenance, manifest["build"]["gcc_source_provenance_sha256"]),
                    (patch, manifest["build"]["patch_sha256"])):
                _reject_symlink_components(path)
                if not path.is_file() or sha256(path) != expected:
                    raise ValueError("s2102 scalar-IV source provenance differs from fixed contract")
    if manifest["workload_id"] in ORIGINAL_PORTABLE_TSVC_REDUCTION_WORKLOADS:
        kernel = manifest["dimensions"]["kernel"]
        source_root = (HERE.parents[3] / "examples/rocket_cost_model/microbench"
                       / f"compiler_kernels_c/tsvc_original_{kernel}_v1")
        for field, filename in manifest["source"]["source_files"].items():
            source = source_root / filename
            _reject_symlink_components(source)
            if (not source.is_file()
                    or sha256(source) != manifest["source"]["source_sha256"][field]):
                raise ValueError("original TSVC reduction source differs from fixed contract: "
                                 + filename)
    if manifest["workload_id"] in ORIGINAL_PORTABLE_TSVC_BATCH_WORKLOADS:
        for kernel, contract in manifest["source"]["source_contracts"].items():
            original = fixed_manifest(f"tsvc-original-{kernel}-v1")
            if (sha256(MANIFEST_PATHS[f"tsvc-original-{kernel}-v1"])
                    != contract["original_contract_sha256"]
                    or contract["source"] != original["source"]):
                raise ValueError("portable TSVC batch source contract changed: " + kernel)
            source_root = (HERE.parents[3] / "examples/rocket_cost_model/microbench"
                           / f"compiler_kernels_c/tsvc_original_{kernel}_v1")
            for field, filename in contract["source"]["source_files"].items():
                source = source_root / filename
                _reject_symlink_components(source)
                if (not source.is_file()
                        or sha256(source) != contract["source"]["source_sha256"][field]):
                    raise ValueError("original TSVC batch source differs from fixed contract: "
                                     + kernel + "/" + filename)
    for name, variant in manifest["variants"].items():
        binary = bundle / variant["path"]
        if sha256(binary) != variant["elf_sha256"]:
            raise ValueError("ELF hash differs from the admitted " + name + " identity")
        verify_static_riscv64_elf(binary)
        if manifest["workload_id"] == "tracerv-transport-smoke-v1":
            source = HERE.parents[3] / manifest["source"]["assembly"]
            if source.is_symlink() or not source.is_file() \
                    or sha256(source) != manifest["source"]["assembly_sha256"]:
                raise ValueError("trace probe assembly source hash differs from fixed contract")
            trace_probe_metadata(binary, manifest["trace_transport"])
    if manifest["workload_id"] in {
            "direct-strided-generalization-v1", "direct-strided-entry-v1"}:
        source_root = HERE.parents[3] / "examples/rocket_cost_model/microbench/compiler_kernels_c/direct_strided_generalization_v1"
        for field, filename in (("bench_sha256", "bench.c"), ("kernels_sha256", "kernels.c")):
            source = source_root / filename
            _reject_symlink_components(source)
            if not source.is_file() or sha256(source) != manifest["source"][field]:
                raise ValueError("direct-strided holdout source differs from fixed contract")
    if manifest["workload_id"] in STRIDED_MEMORY_INTERACTION_WORKLOADS:
        repo = HERE.parents[3]
        source_root = (repo / "examples/rocket_cost_model/microbench/compiler_kernels_c"
                       / "direct_strided_entry_holdout_v1")
        for field, filename in (("bench_sha256", "bench.c"),
                                ("kernels_sha256", "kernels.c")):
            source = source_root / filename
            _reject_symlink_components(source)
            if not source.is_file() or sha256(source) != manifest["source"][field]:
                raise ValueError("strided-interaction source differs from fixed contract")
        for field in ("local_screen_path",):
            artifact = repo / manifest["source"][field]
            _reject_symlink_components(artifact)
            if (not artifact.is_file()
                    or sha256(artifact) != manifest["source"]["local_screen_sha256"]):
                raise ValueError("strided-interaction compiler screen differs from contract")
        for relative, expected in manifest["source"]["profile_sha256"].items():
            profile = repo / relative
            _reject_symlink_components(profile)
            if not profile.is_file() or sha256(profile) != expected:
                raise ValueError("strided-interaction profile differs from fixed contract")
    if manifest["workload_id"] in SHORTTRIP_DIRECT_STRIDED_WORKLOADS:
        source_root = HERE.parents[3] / "examples/rocket_cost_model/microbench/compiler_kernels_c/direct_strided_generalization_v1"
        for field, filename in (("bench_sha256", "bench.c"),
                                ("kernels_sha256", "kernels.c")):
            source = source_root / filename
            _reject_symlink_components(source)
            if not source.is_file() or sha256(source) != manifest["source"][field]:
                raise ValueError("short-trip direct-strided source differs from fixed contract")
        patch = HERE.parents[3] / manifest["source"]["candidate_patch_path"]
        validation = HERE.parents[3] / manifest["source"]["local_validation_path"]
        for path, field in ((patch, "candidate_patch_sha256"),
                            (validation, "local_validation_sha256")):
            _reject_symlink_components(path)
            if not path.is_file() or sha256(path) != manifest["source"][field]:
                raise ValueError("short-trip direct-strided evidence differs from fixed contract")
    if manifest["workload_id"] in N24_DIRECT_STRIDED_WORKLOADS:
        source_root = HERE.parents[3] / "examples/rocket_cost_model/microbench/compiler_kernels_c/direct_strided_request_n24_v1"
        for field, filename in (("bench_sha256", "bench.c"),
                                ("kernels_sha256", "kernels.c")):
            source = source_root / filename
            _reject_symlink_components(source)
            if not source.is_file() or sha256(source) != manifest["source"][field]:
                raise ValueError("N=24 direct-strided source differs from fixed contract")
        proposal = HERE.parents[3] / manifest["source"]["proposal_path"]
        _reject_symlink_components(proposal)
        if not proposal.is_file() or sha256(proposal) != manifest["source"]["proposal_sha256"]:
            raise ValueError("N=24 CHIA proposal differs from fixed contract")
    if manifest["workload_id"] == "direct-strided-entry-v1":
        patch = HERE.parents[3] / "examples/rocket_cost_model/candidates/saturn-direct-strided-entry-v1/entry-cost.patch"
        _reject_symlink_components(patch)
        if (not patch.is_file()
                or sha256(patch) != manifest["source"]["cost_patch_sha256"]):
            raise ValueError("direct-strided entry patch differs from fixed contract")
    if manifest["workload_id"] in {
            "direct-strided-entry-holdout-v1", "direct-strided-entry16-eval-v1",
            "comprehensive-v2-direct-strided-load-request-v1"}:
        source_dir = ("direct_strided_entry_holdout_v1"
                      if manifest["workload_id"] in {
                          "direct-strided-entry-holdout-v1",
                          "comprehensive-v2-direct-strided-load-request-v1"}
                      else "direct_strided_entry16_eval_v1")
        source_root = HERE.parents[3] / "examples/rocket_cost_model/microbench/compiler_kernels_c" / source_dir
        for field, filename in (("bench_sha256", "bench.c"), ("kernels_sha256", "kernels.c")):
            source = source_root / filename
            _reject_symlink_components(source)
            if not source.is_file() or sha256(source) != manifest["source"][field]:
                raise ValueError("direct-strided entry holdout source differs from fixed contract")
        patch_path = manifest["source"].get("cost_patch_path")
        if patch_path:
            if Path(patch_path).is_absolute() or ".." in Path(patch_path).parts:
                raise ValueError("V2 source patch path escapes the repository")
            patch = HERE.parents[3] / patch_path
        else:
            patch = HERE.parents[3] / "examples/rocket_cost_model/candidates/saturn-direct-strided-entry-v1/entry-cost.patch"
        _reject_symlink_components(patch)
        if not patch.is_file() or sha256(patch) != manifest["source"]["cost_patch_sha256"]:
            raise ValueError("direct-strided entry holdout patch differs from fixed contract")
    if manifest["workload_id"] == "tsvc-s114-direct-strided-cycle-v1":
        patch_name = manifest["source"]["ordered_cycle_patch"]
        if Path(patch_name).is_absolute() or ".." in Path(patch_name).parts:
            raise ValueError("s114 source patch path must remain inside the repository")
        patch_path = HERE.parents[3] / patch_name
        _reject_symlink_components(patch_path)
        if (not patch_path.is_file()
                or sha256(patch_path) != manifest["source"]["ordered_cycle_patch_sha256"]):
            raise ValueError("s114 ordered-cycle source patch differs from fixed contract")
    if manifest["workload_id"] == "s114-bounded-cycle-v1":
        source_name = manifest["source"]["kernel_source"]
        if Path(source_name).is_absolute() or ".." in Path(source_name).parts:
            raise ValueError("s114 bounded source path escapes the repository")
        source_path = HERE.parents[3] / source_name
        _reject_symlink_components(source_path)
        if (not source_path.is_file()
                or sha256(source_path) != manifest["source"]["kernel_sha256"]):
            raise ValueError("s114 bounded kernel source differs from fixed contract")
    if manifest["workload_id"] == "s114-sequence-isolation-v1":
        source_name = manifest["source"]["kernel_source"]
        if Path(source_name).is_absolute() or ".." in Path(source_name).parts:
            raise ValueError("s114 isolation source path escapes the repository")
        source_path = HERE.parents[3] / source_name
        _reject_symlink_components(source_path)
        if (not source_path.is_file()
                or sha256(source_path) != manifest["source"]["kernel_sha256"]):
            raise ValueError("s114 isolation source differs from fixed contract")
    if manifest["workload_id"] in S114_TAIL_SWEEP_WORKLOADS:
        source_name = manifest["source"]["kernel_source"]
        if Path(source_name).is_absolute() or ".." in Path(source_name).parts:
            raise ValueError("s114 tail-sweep source path escapes the repository")
        source_path = HERE.parents[3] / source_name
        _reject_symlink_components(source_path)
        if (not source_path.is_file()
                or sha256(source_path) != manifest["source"]["kernel_sha256"]):
            raise ValueError("s114 tail-sweep source differs from fixed contract")
    return {
        "schema": "saturn-generic-c-intake-v1",
        "workload_id": manifest["workload_id"],
        "manifest_sha256": sha256(bundle / "manifest.json"),
        "elf_sha256": {name: item["elf_sha256"] for name, item in manifest["variants"].items()},
    }


def verify_static_riscv64_elf(path: Path) -> None:
    """Reject non-ELF, non-RISC-V or dynamically linked executables."""
    path = Path(path)
    with path.open("rb") as stream:
        header = stream.read(64)
        if len(header) != 64 or header[:4] != b"\x7fELF" or header[4] != 2 or header[5] != 1:
            raise ValueError("program must be a little-endian ELF64")
        if int.from_bytes(header[18:20], "little") != 243:
            raise ValueError("program must target RISC-V")
        if int.from_bytes(header[16:18], "little") not in (2, 3):
            raise ValueError("program must be an executable or PIE")
        phoff = int.from_bytes(header[32:40], "little")
        phentsize = int.from_bytes(header[54:56], "little")
        phnum = int.from_bytes(header[56:58], "little")
        if not phoff or phentsize < 4 or not phnum or phoff + phentsize * phnum > path.stat().st_size:
            raise ValueError("invalid ELF program-header table")
        stream.seek(phoff)
        kinds = [int.from_bytes(stream.read(phentsize)[:4], "little") for _ in range(phnum)]
    if 3 in kinds or 1 not in kinds:
        raise ValueError("program must be static and contain a loadable segment")


def _elf_trace_symbols(path: Path) -> tuple[dict[str, int], list[tuple[int, int, int, int]]]:
    """Read ELF64 RISC-V symbols and PT_LOAD mappings for the fixed trace probe."""
    data = Path(path).read_bytes()
    if len(data) < 64 or data[:6] != b"\x7fELF\x02\x01":
        raise ValueError("trace probe must be little-endian ELF64")
    if struct.unpack_from("<H", data, 18)[0] != 243:
        raise ValueError("trace probe ELF is not RISC-V")
    phoff = struct.unpack_from("<Q", data, 32)[0]
    shoff = struct.unpack_from("<Q", data, 40)[0]
    phentsize, phnum = struct.unpack_from("<HH", data, 54)
    shentsize, shnum = struct.unpack_from("<HH", data, 58)
    if (not phoff or phentsize < 56 or not phnum or phoff + phentsize * phnum > len(data)
            or not shoff or shentsize < 64 or not shnum or shoff + shentsize * shnum > len(data)):
        raise ValueError("trace probe ELF tables are malformed")
    loads = []
    for index in range(phnum):
        off = phoff + index * phentsize
        kind, flags, file_off, vaddr, _, filesz, _, _ = struct.unpack_from("<IIQQQQQQ", data, off)
        if kind == 1 and flags & 1:
            if file_off + filesz > len(data):
                raise ValueError("trace probe executable segment is malformed")
            loads.append((vaddr, file_off, filesz, flags))
    sections = [struct.unpack_from("<IIQQQQIIQQ", data, shoff + i * shentsize)
                for i in range(shnum)]
    symbols: dict[str, int] = {}
    for section in sections:
        _, kind, _, _, offset, size, link, _, _, entsize = section
        if kind != 2:
            continue
        if link >= len(sections) or entsize < 24 or size % entsize:
            raise ValueError("trace probe symbol table is malformed")
        string_section = sections[link]
        str_off, str_size = string_section[4], string_section[5]
        strings = data[str_off:str_off + str_size]
        if len(strings) != str_size:
            raise ValueError("trace probe string table is malformed")
        for cursor in range(offset, offset + size, entsize):
            name_off, _, _, _, value, _ = struct.unpack_from("<IBBHQQ", data, cursor)
            if name_off == 0 or name_off >= len(strings):
                continue
            end = strings.find(b"\0", name_off)
            if end < 0:
                raise ValueError("trace probe symbol name is unterminated")
            name = strings[name_off:end].decode("ascii")
            if name:
                if name in symbols and symbols[name] != value:
                    raise ValueError("trace probe has ambiguous symbol")
                symbols[name] = value
    return symbols, loads


def trace_probe_metadata(path: Path, trace: dict) -> dict:
    """Bind symbol-derived PCs and prove all expected code bytes are RVC."""
    symbols, loads = _elf_trace_symbols(path)
    names = [trace["start_symbol"], *trace["expected_pc_symbols"],
             *trace["forbidden_pc_symbols"], trace["end_symbol"]]
    if any(name not in symbols for name in names):
        raise ValueError("trace probe ELF is missing a contract symbol")
    start, end = symbols[trace["start_symbol"]], symbols[trace["end_symbol"]]
    if start == end:
        raise ValueError("trace PC range is invalid")
    address_contract = trace.get("linked_symbol_addresses")
    required_address_names = set(names) | {"trace_call"}
    if (not isinstance(address_contract, dict)
            or not required_address_names.issubset(address_contract)
            or any(
                symbols.get(name) != int(address, 0)
                for name, address in address_contract.items())):
        raise ValueError("linked trace probe symbol addresses differ from fixed contract")
    opcodes = {**trace["rvc_opcode_bytes_le"], **trace["forbidden_rvc_opcode_bytes_le"]}
    if (set(trace["rvc_opcode_bytes_le"]) != set(trace["expected_pc_symbols"])
            or set(trace["forbidden_rvc_opcode_bytes_le"]) != set(trace["forbidden_pc_symbols"])):
        raise ValueError("trace opcode and expected/forbidden PC symbol sets differ")
    for name, expected_hex in opcodes.items():
        address = symbols[name]
        in_probe = start <= address <= symbols["pc_ret"]
        is_return_site = (name == "trace_return_pc" and address == end)
        if not (in_probe or is_return_site):
            raise ValueError("expected trace PC lies outside the fixed trigger range")
        segment = next(((vaddr, offset, size) for vaddr, offset, size, _ in loads
                        if vaddr <= address and address + 2 <= vaddr + size), None)
        if segment is None:
            raise ValueError("trace instruction is outside executable ELF bytes")
        vaddr, offset, _ = segment
        actual = Path(path).read_bytes()[offset + address - vaddr:offset + address - vaddr + 2]
        if actual.hex() != expected_hex or int.from_bytes(actual, "little") & 3 == 3:
            raise ValueError("trace probe instruction differs from its pinned 16-bit RVC encoding")
    pcs = [symbols[name] for name in trace["expected_pc_symbols"]]
    if pcs != sorted(pcs) and trace.get("expected_pc_order") != "dynamic-branch-path":
        raise ValueError("trace PC contract is not in dynamic order")
    return {"start_pc": start, "end_pc": end,
            "expected_pcs": pcs,
            "forbidden_pcs": [symbols[name] for name in trace["forbidden_pc_symbols"]]}


def _reject_symlink_components(path: Path) -> None:
    """Reject symlinks in every lexical component of an absolute path."""
    path = Path(os.path.abspath(path))
    current = Path(path.anchor)
    for component in path.parts[1:]:
        current /= component
        if current.is_symlink():
            raise ValueError("trace capture destination cannot traverse symlinks")


def _expected_prefix(manifest: dict) -> tuple[str, ...]:
    correctness = manifest["correctness"]
    if "prefix_lines" in correctness:
        return tuple(correctness["prefix_lines"])
    measurement = manifest["measurement"]
    meta = (f"# {measurement['protocol']},N={correctness['n']},"
            f"repetitions={measurement['calls_per_sample']},"
            f"trials={measurement['trials_per_kernel']},"
            f"expected={correctness['expected_repeated_sum']}")
    return (correctness["stdout_line"], meta,
            ",".join(measurement.get("csv_columns", REDUCTION_COLUMNS)))


def _validate_direct_strided_n24_stdout(text: str, manifest: dict) -> dict:
    """Validate scale, full-array oracle and timing rows for the fixed N=24 batch."""
    lines = text.splitlines()
    measurement = manifest["measurement"]
    scale = measurement["counter_scale"]
    kernels = measurement["kernels"]
    calls = scale["calls"]
    scale_re = re.compile(
        r"^N24_COUNTER_SCALE\|kernel=([a-z0-9-]+)\|calls=([0-9]+)"
        r"\|cycles=([0-9]+)\|checksum=([0-9a-f]{16})$")
    scale_rows = [line for line in lines if line.startswith("N24_COUNTER_SCALE|")]
    expected_order = [(kernel, count) for kernel in kernels for count in calls]
    parsed_scale = [scale_re.fullmatch(line) for line in scale_rows]
    if len(parsed_scale) != len(expected_order) or any(row is None for row in parsed_scale):
        raise ValueError("N=24 counter-scale records are missing or malformed")
    scale_data = {}
    for row, (kernel, count), checksum in zip(
            parsed_scale, expected_order,
            [value for name in kernels for value in scale["expected_checksums"][name]],
            strict=True):
        if (row.group(1) != kernel or int(row.group(2)) != count
                or row.group(4) != checksum):
            raise ValueError("N=24 scale cases, order or oracle checksums differ")
        scale_data.setdefault(kernel, []).append(int(row.group(3)))
    summaries = []
    summary_re = re.compile(
        r"^N24_COUNTER_SCALE_SUMMARY\|kernel=([a-z0-9-]+)"
        r"\|ratio2=([0-9]+\.[0-9]{6})\|ratio4=([0-9]+\.[0-9]{6})"
        r"\|status=(pass|fail)$")
    summary_lines = [line for line in lines if line.startswith("N24_COUNTER_SCALE_SUMMARY|")]
    for line, kernel in zip(summary_lines, kernels, strict=False):
        parsed = summary_re.fullmatch(line)
        if parsed is None or parsed.group(1) != kernel:
            raise ValueError("N=24 scale summary is malformed or out of order")
        c1, c2, c4 = scale_data[kernel]
        ratio2, ratio4 = c2 / c1 if c1 else 0.0, c4 / c1 if c1 else 0.0
        passes = (min(c1, c2, c4) > 0
                  and scale["ratio2_min"] <= ratio2 <= scale["ratio2_max"]
                  and scale["ratio4_min"] <= ratio4 <= scale["ratio4_max"])
        if (abs(float(parsed.group(2)) - ratio2) > 1e-5
                or abs(float(parsed.group(3)) - ratio4) > 1e-5
                or (parsed.group(4) == "pass") != passes):
            raise ValueError("N=24 scale summary disagrees with raw counter values")
        summaries.append({"kernel": kernel, "ratio2": ratio2, "ratio4": ratio4,
                          "status": "pass" if passes else "fail"})
    if len(summary_lines) != len(kernels):
        raise ValueError("N=24 scale summaries are missing")
    gate_lines = [line for line in lines if line.startswith("N24_COUNTER_GATE|")]
    scale_pass = all(record["status"] == "pass" for record in summaries)
    expected_gate = ("N24_COUNTER_GATE|status=pass|timing=enabled" if scale_pass
                     else "N24_COUNTER_GATE|status=fail|timing=not-run")
    if gate_lines != [expected_gate]:
        raise ValueError("N=24 timing gate disagrees with per-kernel scale results")
    case_lines = [line for line in lines if line.startswith("DIRECT_STRIDED_N24|case=")]
    expected_cases = [f"DIRECT_STRIDED_N24|case={kernel}|status=pass" for kernel in kernels]
    final_lines = [line for line in lines if line.startswith("DIRECT_STRIDED_N24|result=")]
    final_re = re.compile(
        r"^DIRECT_STRIDED_N24\|result=complete\|failed_cases=0\|scale_failures=([0-4])$")
    if case_lines != expected_cases or len(final_lines) != 1 or final_re.fullmatch(final_lines[0]) is None:
        raise ValueError("N=24 full-array correctness markers are incomplete or failed")
    reported_scale_failures = int(final_re.fullmatch(final_lines[0]).group(1))
    if reported_scale_failures != sum(item["status"] != "pass" for item in summaries):
        raise ValueError("N=24 final scale-failure count disagrees with scale rows")
    fixed_non_csv = [line for line in lines if not line.startswith((
        "N24_COUNTER_SCALE|", "N24_COUNTER_SCALE_SUMMARY|", "N24_COUNTER_GATE|"))]
    header = [
        "# direct-strided-request-n24-v1,calls=128,trials=5,ordered-fence=iorw",
        ",".join(measurement["csv_columns"]),
    ]
    prefix = expected_cases + [final_lines[0]] + header
    if len(fixed_non_csv) < len(prefix) or fixed_non_csv[:len(prefix)] != prefix:
        raise ValueError("N=24 output header or correctness record differs from contract")
    csv_lines = fixed_non_csv[len(prefix):]
    if not scale_pass:
        if csv_lines:
            raise ValueError("N=24 failed counter gate must suppress all timing rows")
        return {"status": "correctness-only-counter-scale-failed", "timing_valid": False,
                "hardware_cycle_semantics_verified": False, "correctness_passed": True,
                "counter_scale": summaries, "rows": [], "row_count": 0,
                "output_lines": lines}
    expected_rows = [(trial, kernel) for trial in range(measurement["trials_per_kernel"])
                     for kernel in kernels]
    if len(csv_lines) != len(expected_rows):
        raise ValueError("N=24 CSV row count differs from the fixed contract")
    reader = csv.DictReader([header[1], *csv_lines])
    rows = list(reader)
    if reader.fieldnames != measurement["csv_columns"]:
        raise ValueError("N=24 CSV columns differ from the fixed contract")
    for row, (trial, kernel) in zip(rows, expected_rows, strict=True):
        raw, control, adjusted = (int(row[key]) for key in
                                  ("raw_cycles", "control_cycles", "adjusted_cycles"))
        repetitions = measurement["calls_per_sample"]
        if (row["kernel"] != kernel or int(row["trial"]) != trial
                or int(row["order"]) != trial % 2 or int(row["repetitions"]) != repetitions
                or adjusted != raw - control
                or abs(float(row["raw_cycles_per_call"]) - raw / repetitions) > 1e-6
                or abs(float(row["control_cycles_per_call"]) - control / repetitions) > 1e-6
                or abs(float(row["adjusted_cycles_per_call"]) - adjusted / repetitions) > 1e-6):
            raise ValueError("N=24 CSV row differs from fixed order or cycle arithmetic")
    return {"status": "correct-exploratory-cycles", "timing_valid": False,
            "hardware_cycle_semantics_verified": False, "correctness_passed": True,
            "counter_scale": summaries, "rows": rows, "row_count": len(rows),
            "output_lines": lines}


def _validate_comprehensive_v2_mixed_stdout(text: str, manifest: dict,
                                            selector: str | None) -> dict:
    """Validate the fixed mixed V2 oracle, counter gate and complete row set."""
    lines = text.splitlines()
    correctness = manifest["correctness"]
    measurement = manifest["measurement"]
    if len(lines) < 5:
        raise ValueError("mixed V2 output is truncated")
    result_re = re.compile(
        r"^V2_MIXED_RESULT\|status=pass\|role=([a-z0-9_]+)\|checksum=([0-9a-f]{16})$")
    result = result_re.fullmatch(lines[0])
    if result is None or result.group(1) != selector:
        raise ValueError("mixed V2 correctness role marker is missing or misattributed")
    if result.group(2) != correctness["expected_checksum"]:
        raise ValueError("mixed V2 pre-oracle checksum differs from contract")
    scale_re = re.compile(
        r"^COUNTER_SCALE\|iterations=([0-9]+),([0-9]+),([0-9]+)"
        r"\|cycles=([0-9]+),([0-9]+),([0-9]+)"
        r"\|checksum=([0-9a-f]{16}),([0-9a-f]{16}),([0-9a-f]{16})$")
    scale = scale_re.fullmatch(lines[1])
    expected_iterations = measurement["counter_scale"]["iterations"]
    expected_sums = measurement["counter_scale"]["expected_checksums"]
    if (scale is None
            or [int(scale.group(i)) for i in (1, 2, 3)] != expected_iterations
            or [scale.group(i) for i in (7, 8, 9)] != expected_sums):
        raise ValueError("mixed V2 counter-scale inputs/checksums differ from contract")
    cycles = [int(scale.group(i)) for i in (4, 5, 6)]
    ratio2 = cycles[1] / cycles[0] if cycles[0] else 0.0
    ratio4 = cycles[2] / cycles[0] if cycles[0] else 0.0
    bounds = measurement["counter_scale"]
    passed = (min(cycles) > 0
              and bounds["ratio2_min"] <= ratio2 <= bounds["ratio2_max"]
              and bounds["ratio4_min"] <= ratio4 <= bounds["ratio4_max"])
    summary_re = re.compile(
        r"^COUNTER_SCALE_SUMMARY\|ratio2=([0-9]+\.[0-9]{6})"
        r"\|ratio4=([0-9]+\.[0-9]{6})\|status=(pass|fail)$")
    summary = summary_re.fullmatch(lines[2])
    if (summary is None or abs(float(summary.group(1)) - ratio2) > 1e-5
            or abs(float(summary.group(2)) - ratio4) > 1e-5
            or (summary.group(3) == "pass") != passed):
        raise ValueError("mixed V2 counter-scale summary disagrees with raw cycles")
    expected_gate = ("COUNTER_GATE|pass|timing=enabled" if passed
                     else "COUNTER_GATE|fail|timing=not-run")
    if lines[3] != expected_gate:
        raise ValueError("mixed V2 timing gate disagrees with counter scale")
    post_re = re.compile(
        r"^V2_MIXED_POST_ORACLE\|status=pass\|checksum=([0-9a-f]{16})$")
    if passed:
        expected_header = ",".join(measurement["csv_columns"])
        expected_rows = [(trial, kernel)
                         for trial in range(measurement["trials_per_kernel"])
                         for kernel in measurement["kernels"]]
        if lines[4] != expected_header or len(lines) != 6 + len(expected_rows):
            raise ValueError("mixed V2 timing header or row count differs from contract")
        reader = csv.DictReader([lines[4], *lines[5:-1]])
        rows = list(reader)
        if reader.fieldnames != measurement["csv_columns"]:
            raise ValueError("mixed V2 CSV columns differ from contract")
        for row, (trial, kernel) in zip(rows, expected_rows, strict=True):
            reps = measurement["repetitions_by_kernel"][kernel]
            raw, control, adjusted = (int(row[name]) for name in
                                      ("raw_cycles", "control_cycles", "adjusted_cycles"))
            if (row["kernel"] != kernel or int(row["trial"]) != trial
                    or int(row["order"]) != (trial & 1)
                    or int(row["repetitions"]) != reps or raw <= 0 or control < 0
                    or adjusted != raw - control):
                raise ValueError("mixed V2 row differs from fixed order or cycle arithmetic")
        post = post_re.fullmatch(lines[-1])
        timing_valid = True
    else:
        if len(lines) != 5:
            raise ValueError("mixed V2 counter-gate failure must suppress all timing rows")
        post = post_re.fullmatch(lines[4])
        rows = []
        timing_valid = False
    if post is None or post.group(1) != correctness["expected_checksum"]:
        raise ValueError("mixed V2 post-oracle is missing or differs from pre-oracle")
    return {"status": "correct-exploratory-cycles" if timing_valid else
            "correctness-only-counter-scale-failed",
            "correctness_passed": True, "timing_valid": timing_valid,
            "hardware_cycle_semantics_verified": False,
            "output_hash": correctness["expected_checksum"],
            "counter_scale": {"iterations": expected_iterations, "cycles": cycles,
                              "ratio2": ratio2, "ratio4": ratio4,
                              "status": "pass" if passed else "fail"},
            "rows": rows, "row_count": len(rows), "output_lines": lines}


def validate_cycle_stdout(text: str, manifest: dict | None = None,
                          selector: str | None = None) -> dict:
    """Validate the fixed correctness prefix, complete CSV and cycle arithmetic."""
    if manifest is None:
        manifest = fixed_manifest()
    manifest = validate_manifest(manifest)
    if manifest["workload_id"] in INTEGRATED_CAMPAIGN_WORKLOADS:
        return _validate_integrated_campaign_stdout(text, manifest, selector)
    if manifest["workload_id"] in COMPREHENSIVE_V2_MIXED_WORKLOADS:
        return _validate_comprehensive_v2_mixed_stdout(text, manifest, selector)
    if manifest["workload_id"] == "arithmetic-autovec-boundary-cycle-v2":
        return _validate_arithmetic_boundary_stdout(text, manifest)
    if manifest["workload_id"] in N24_DIRECT_STRIDED_WORKLOADS:
        return _validate_direct_strided_n24_stdout(text, manifest)
    if manifest["workload_id"] == "direct-strided-entry16-eval-v1":
        lines = text.splitlines()
        measurement = manifest["measurement"]
        scale_contract = measurement["counter_scale"]
        scale_pattern = re.compile(
            r"^COUNTER_SCALE\|iters=([0-9]+)\|cycles=([0-9]+)\|checksum=([0-9a-f]{16})$")
        scale_lines = [line for line in lines if line.startswith("COUNTER_SCALE|")]
        scales = [scale_pattern.fullmatch(line) for line in scale_lines]
        expected_checksums = scale_contract["expected_checksums"]
        expected_iterations = scale_contract["iterations"]
        if (len(scales) != 3 or any(item is None for item in scales)
                or [int(item.group(1)) for item in scales] != expected_iterations
                or [item.group(3) for item in scales] != expected_checksums):
            raise ValueError("entry16 counter-scale records differ from the fixed contract")
        cycles = [int(item.group(2)) for item in scales]
        ratio2 = cycles[1] / cycles[0] if cycles[0] else 0.0
        ratio4 = cycles[2] / cycles[0] if cycles[0] else 0.0
        summary_pattern = re.compile(
            r"^COUNTER_SCALE_SUMMARY\|ratio2=([0-9]+\.[0-9]{6})"
            r"\|ratio4=([0-9]+\.[0-9]{6})\|status=(pass|fail)$")
        summaries = [summary_pattern.fullmatch(line) for line in lines
                     if line.startswith("COUNTER_SCALE_SUMMARY|")]
        if len(summaries) != 1 or summaries[0] is None:
            raise ValueError("entry16 counter-scale summary is missing or malformed")
        summary = summaries[0]
        if (abs(float(summary.group(1)) - ratio2) > 1e-5
                or abs(float(summary.group(2)) - ratio4) > 1e-5):
            raise ValueError("entry16 counter-scale ratios disagree with raw cycles")
        scale_pass = (all(value > 0 for value in cycles)
                      and scale_contract["ratio2_min"] <= ratio2 <= scale_contract["ratio2_max"]
                      and scale_contract["ratio4_min"] <= ratio4 <= scale_contract["ratio4_max"])
        if (summary.group(3) == "pass") != scale_pass:
            raise ValueError("entry16 counter-scale status disagrees with raw cycles")
        gate_lines = [line for line in lines if line.startswith("COUNTER_GATE|")]
        expected_gate = ("COUNTER_GATE|pass|timing=enabled" if scale_pass
                         else "COUNTER_GATE|fail|timing=not-run")
        if gate_lines != [expected_gate]:
            raise ValueError("entry16 counter timing gate is missing or inconsistent")
        without_gate = [line for line in lines if not line.startswith((
            "COUNTER_SCALE|", "COUNTER_SCALE_SUMMARY|", "COUNTER_GATE|"))]
        prefix = _expected_prefix(manifest)
        if tuple(without_gate[:len(prefix) - (0 if scale_pass else 1)]) != \
                prefix[:len(prefix) - (0 if scale_pass else 1)]:
            raise ValueError("entry16 fixed correctness prefix differs from contract")
        if not scale_pass:
            if len(without_gate) != len(prefix) - 1:
                raise ValueError("failed counter gate must suppress all timing rows")
            return {"status": "correctness-only-counter-scale-failed",
                    "timing_valid": False, "hardware_cycle_semantics_verified": False,
                    "counter_scale": {"iterations": expected_iterations,
                                      "cycles": cycles, "ratio2": ratio2,
                                      "ratio4": ratio4, "status": "fail"},
                    "rows": [], "row_count": 0, "correctness_passed": True,
                    "output_lines": lines}
        text = "\n".join(without_gate) + "\n"
    if manifest["workload_id"] == "s114-bounded-cycle-v1":
        return _validate_s114_bounded_stdout(text, manifest)
    if manifest["workload_id"] == "s114-sequence-isolation-v1":
        lines = text.splitlines()
        protocol = manifest["correctness"]["stdout_protocol"]
        cases = manifest["correctness"]["case_names"]
        if len(lines) != len(cases) + 2 or lines[0] != protocol["main_entry"]:
            raise ValueError("s114 isolation output does not contain the complete fixed case set")
        case_results = []
        for line, case_name in zip(lines[1:-1], cases):
            match = re.fullmatch(
                r"SATURN_S114_ISOLATE\|case=([a-z0-9-]+)\|status=(pass|fail)", line)
            if not match or match.group(1) != case_name \
                    or match.group(2) not in protocol["allowed_case_status"]:
                raise ValueError("s114 isolation case results differ from fixed order or status set")
            case_results.append({"case": case_name, "status": match.group(2)})
        failures = sum(item["status"] == "fail" for item in case_results)
        if lines[-1] != protocol["final_line"].format(count=failures):
            raise ValueError("s114 isolation final failure count differs from case results")
        passed = failures == 0
        return {"status": "correct-no-timing" if passed else "diagnostic-complete-no-timing",
                "timing_valid": False, "hardware_cycle_semantics_verified": False,
                "rows": [], "row_count": 0, "correctness_passed": passed,
                "case_results": case_results, "failed_cases": failures,
                "output_lines": lines}
    if manifest["workload_id"] in S114_TAIL_SWEEP_WORKLOADS:
        lines = text.splitlines()
        protocol = manifest["correctness"]["stdout_protocol"]
        counts = manifest["correctness"]["outer_counts"]
        if len(lines) != 2 * len(counts) + 2 or lines[0] != protocol["main_entry"]:
            raise ValueError("s114 tail sweep output does not contain the complete fixed case set")
        case_results = []
        for i, count in enumerate(counts):
            start, result = lines[1 + 2 * i:3 + 2 * i]
            if start != protocol["start_line"].format(outer=count):
                raise ValueError("s114 tail sweep cases differ from the fixed order")
            match = re.fullmatch(
                rf"SATURN_S114_TAIL\|outer={count}\|status=(pass|fail)", result)
            if not match:
                raise ValueError("s114 tail sweep result line is malformed or out of order")
            case_results.append({"outer": count, "status": match.group(1)})
        failures = sum(item["status"] == "fail" for item in case_results)
        if lines[-1] != protocol["final_line"].format(count=failures):
            raise ValueError("s114 tail sweep final failure count differs from case results")
        passed = failures == 0
        return {"status": "correct-no-timing" if passed else "diagnostic-complete-no-timing",
                "timing_valid": False, "hardware_cycle_semantics_verified": False,
                "rows": [], "row_count": 0, "correctness_passed": passed,
                "case_results": case_results, "failed_cases": failures,
                "output_lines": lines}
    if manifest["workload_id"] == "integer-divrem-cost-sensitivity-v1":
        return _validate_integer_divrem_stdout(text, manifest)
    if manifest["workload_id"] in DIVREM_V2_WORKLOADS:
        return _validate_integer_divrem_v2_stdout(text, manifest, selector)
    if manifest["workload_id"] in DIVREM_N12_WORKLOADS:
        return _validate_integer_divrem_v2_stdout(text, manifest, selector)
    if manifest["workload_id"] == "tsvc-s114-direct-strided-cycle-v1":
        return _validate_s114_stdout(text, manifest, selector)
    if manifest["workload_id"] == "tsvc-validation-batch-v1":
        return _validate_tsvc_validation_batch_stdout(text, manifest, selector)
    if manifest["workload_id"] == "tsvc2-portable-s000-v1":
        return _validate_tsvc2_portable_s000_stdout(text, manifest, selector)
    if manifest["workload_id"] in ORIGINAL_PORTABLE_TSVC_WORKLOADS:
        return _validate_tsvc_original_stdout(text, manifest, selector)
    if manifest["workload_id"] in ORIGINAL_PORTABLE_TSVC_REDUCTION_WORKLOADS:
        return _validate_tsvc_original_reduction_stdout(text, manifest, selector)
    if manifest["workload_id"] in {"tsvc-s116-cycle-v1", "tsvc-s2102-cycle-v1",
                                    "tsvc-s31111-cycle-v1", "tracerv-transport-smoke-v1"}:
        return _validate_tsvc_stdout(text, manifest, selector)
    lines = text.splitlines()
    prefix = _expected_prefix(manifest)
    if len(lines) < len(prefix) or tuple(lines[:len(prefix)]) != prefix:
        raise ValueError("guest stdout correctness/protocol header differs from fixed contract")
    rows = list(csv.DictReader(lines[len(prefix) - 1:]))
    measurement = manifest["measurement"]
    repetitions = measurement["calls_per_sample"]
    trials = measurement["trials_per_kernel"]
    columns = tuple(measurement.get("csv_columns", REDUCTION_COLUMNS))
    if "trip_counts" in measurement:
        expected_order = [(measurement["case_name"], n, trial, trial & 1)
                          for n in measurement["trip_counts"] for trial in range(trials)]
    else:
        expected_order = [(kernel, None, trial,
                           trial & 1 if measurement.get("alternating_trial_order") else None)
                          for trial in range(trials)
                          for kernel in measurement.get("kernels", REDUCTION_KERNELS)]
    if len(rows) != len(expected_order):
        raise ValueError("CSV row count differs from the fixed protocol")
    normalized = []
    for row, (expected_case, expected_n, expected_trial, expected_order_bit) in zip(
            rows, expected_order, strict=True):
        if set(row) != set(columns) or row.get("kernel") != expected_case:
            raise ValueError("CSV columns or case order differ from the fixed protocol")
        if expected_n is not None:
            if not row["n"].isdigit() or int(row["n"]) != expected_n:
                raise ValueError("CSV trip count is invalid or out of order")
        if not row["trial"].isdigit() or int(row["trial"]) != expected_trial:
            raise ValueError("CSV trial index is invalid or repeated")
        if expected_order_bit is not None and (not row["order"].isdigit()
                                               or int(row["order"]) != expected_order_bit):
            raise ValueError("CSV measurement order differs from the alternating protocol")
        if not row["repetitions"].isdigit() or int(row["repetitions"]) != repetitions:
            raise ValueError("CSV repetition count differs from the fixed protocol")
        for field in ("raw_cycles", "control_cycles", "adjusted_cycles"):
            if not re.fullmatch(r"-?[0-9]+", row[field]):
                raise ValueError("CSV cycle count is not an integer")
        raw = int(row["raw_cycles"])
        control = int(row["control_cycles"])
        adjusted = int(row["adjusted_cycles"])
        if raw <= 0 or control <= 0 or adjusted != raw - control:
            raise ValueError("CSV cycle arithmetic is inconsistent")
        call_fields = [name for name in columns if name.endswith("_per_call")]
        per_call = {}
        try:
            for field in call_fields:
                per_call[field] = float(row[field])
        except (TypeError, ValueError) as exc:
            raise ValueError("CSV per-call cycle value is malformed") from exc
        totals = {"raw_cycles_per_call": raw / repetitions,
                  "control_cycles_per_call": control / repetitions,
                  "adjusted_cycles_per_call": adjusted / repetitions}
        for field, actual in per_call.items():
            if not math.isfinite(actual) or abs(actual - totals[field]) > 0.00051:
                raise ValueError("CSV per-call values do not match cycle totals")
        record = {key: row[key] for key in ("kernel", "n", "trial", "order") if key in row}
        record.update(repetitions=repetitions, raw_cycles=raw, control_cycles=control,
                      adjusted_cycles=adjusted, **per_call)
        normalized.append(record)
    result = {"rows": normalized, "row_count": len(normalized),
              "raw_cycles_primary": True, "adjusted_cycles_diagnostic_only": True}
    if manifest["workload_id"] in STRIDED_MEMORY_INTERACTION_WORKLOADS:
        prefix = _expected_prefix(manifest)
        if tuple(lines[:len(prefix)]) != prefix:
            raise ValueError("strided-memory interaction correctness prefix differs from contract")
        result.update(status="correct-exploratory-cycles", correctness_passed=True,
                      timing_valid=False, hardware_cycle_semantics_verified=False,
                      oracle_protocol_sha256=hashlib.sha256(
                          "\n".join(prefix).encode()).hexdigest())
    return result


def _validate_integrated_campaign_stdout(text: str, manifest: dict,
                                         selector: str | None) -> dict:
    """Validate one fixed compiler-role ELF from the 22-case campaign bundle."""
    if selector not in manifest["variants"]:
        raise ValueError("campaign output selector is outside the fixed suite")
    variant = manifest["variants"][selector]
    lines = text.splitlines()
    records = []
    kind = variant["kind"]
    if kind == "integer-divrem":
        n = variant["trip_count"]
        correct = [line for line in lines if line.startswith("integer-divrem-cost: ")]
        pattern = re.compile(
            r"^CAMPAIGN_TIMING\|family=integer-divrem\|n=([0-9]+)"
            r"\|calls=([0-9]+)\|cycles=([0-9]+)\|observable=([0-9a-f]{16})$")
        rows = [pattern.fullmatch(line) for line in lines
                if line.startswith("CAMPAIGN_TIMING|")]
        if (len(correct) != 1 or not correct[0].startswith(
                f"integer-divrem-cost: pass N={n} checksum=")
                or len(rows) != 1 or rows[0] is None
                or int(rows[0].group(1)) != n
                or int(rows[0].group(2)) != variant["calls_per_sample"]
                or int(rows[0].group(3)) <= 0):
            raise ValueError("campaign DIV/REM oracle or timing differs from fixed contract")
        records.append({"case": variant["suite_cases"][0],
                        "raw_cycles": int(rows[0].group(3)),
                        "calls": int(rows[0].group(2)),
                        "observable": rows[0].group(4), "correctness_passed": True})
    elif kind == "portable":
        case_id, n = variant["case_id"], variant["trip_count"]
        correctness = [line for line in lines if line.startswith("PORTABLE_KERNEL|")]
        if (len(correctness) != 1 or f"case={case_id}|n={n}|" not in correctness[0]
                or not correctness[0].endswith("pass=1")):
            raise ValueError("campaign portable C oracle differs from fixed contract")
        pattern = re.compile(
            r"^CAMPAIGN_TIMING\|family=portable\|case=([0-9]+)\|n=([0-9]+)"
            r"\|calls=([0-9]+)\|cycles=([0-9]+)\|observable=(.+)$")
        rows = [pattern.fullmatch(line) for line in lines
                if line.startswith("CAMPAIGN_TIMING|")]
        if (len(rows) != 1 or rows[0] is None
                or int(rows[0].group(1)) != case_id or int(rows[0].group(2)) != n
                or int(rows[0].group(3)) != variant["calls_per_sample"]
                or int(rows[0].group(4)) <= 0):
            raise ValueError("campaign portable C timing differs from fixed contract")
        records.append({"case": variant["suite_cases"][0],
                        "raw_cycles": int(rows[0].group(4)),
                        "calls": int(rows[0].group(3)),
                        "observable": rows[0].group(5), "correctness_passed": True})
    elif kind == "tsvc-original":
        kernel = variant["kernel"]
        if kernel == "s31111":
            pattern = re.compile(
                r"^TSVC_ORIGINAL_RESULT\|kernel=s31111\|cycles=([0-9]+)"
                r"\|actual=(0x[0-9a-f.]+p[+-][0-9]+)"
                r"\|expected=(0x[0-9a-f.]+p[+-][0-9]+)"
                r"\|input_fnv=([0-9a-f]{16})\|mismatches=0$")
            rows = [pattern.fullmatch(line) for line in lines]
            rows = [row for row in rows if row is not None]
            expected = variant["expected_reduction"]
            actual = float.fromhex(rows[0].group(2)) if len(rows) == 1 else float("nan")
            reference = float.fromhex(rows[0].group(3)) if len(rows) == 1 else float("nan")
            tolerance = 1e-5 * max(1.0, abs(reference))
            if (len(rows) != 1 or int(rows[0].group(1)) <= 0
                    or rows[0].group(3) != expected["expected"]
                    or rows[0].group(4) != expected["input_fnv1a64"]
                    or not math.isfinite(actual) or not math.isfinite(reference)
                    or abs(actual - reference) > tolerance):
                raise ValueError("campaign TSVC reduction oracle or cycles differ from contract")
            records.append({"case": variant["suite_cases"][0],
                            "raw_cycles": int(rows[0].group(1)), "calls": 1,
                            "observable": expected["input_fnv1a64"],
                            "actual_reduction": rows[0].group(2),
                            "reference_reduction": rows[0].group(3),
                            "absolute_error": abs(actual - reference),
                            "oracle_tolerance": tolerance,
                            "correctness_passed": True})
            return {"status": "correct-exploratory-cycles", "timing_valid": True,
                    "hardware_cycle_semantics_verified": False,
                    "correctness_passed": True, "case_results": records,
                    "rows": records, "row_count": len(records)}
        pattern = re.compile(
            rf"^TSVC_ORIGINAL_RESULT\|kernel={re.escape(kernel)}"
            r"\|cycles=([0-9]+)\|actual_fnv=([0-9a-f]{16})"
            r"\|expected_fnv=([0-9a-f]{16})\|mismatches=0$")
        rows = [pattern.fullmatch(line) for line in lines]
        rows = [row for row in rows if row is not None]
        expected = variant["expected_fnv1a64"]
        if (len(rows) != 1 or int(rows[0].group(1)) <= 0
                or rows[0].group(2) != expected or rows[0].group(3) != expected):
            raise ValueError("campaign TSVC full-array oracle or cycles differ from contract")
        records.append({"case": variant["suite_cases"][0],
                        "raw_cycles": int(rows[0].group(1)), "calls": 1,
                        "observable": expected, "correctness_passed": True})
    elif kind == "counter-scale":
        contract = manifest["measurement"]["counter_scale"]
        pattern = re.compile(
            r"^CAMPAIGN_COUNTER_SCALE\|iters=([0-9]+)\|cycles=([0-9]+)"
            r"\|checksum=([0-9a-f]{16})$")
        scales = [pattern.fullmatch(line) for line in lines
                  if line.startswith("CAMPAIGN_COUNTER_SCALE|")]
        if (len(scales) != 3 or any(item is None for item in scales)
                or [int(item.group(1)) for item in scales] != contract["iterations"]
                or [item.group(3) for item in scales] != [
                    contract["expected_checksums"][str(n)]
                    for n in contract["iterations"]]):
            raise ValueError("campaign counter-scale work/checksums differ from contract")
        cycles = [int(item.group(2)) for item in scales]
        ratio2 = cycles[1] / cycles[0] if cycles[0] else 0.0
        ratio4 = cycles[2] / cycles[0] if cycles[0] else 0.0
        summary_pattern = re.compile(
            r"^CAMPAIGN_COUNTER_SCALE_SUMMARY\|ratio2=([0-9]+\.[0-9]{6})"
            r"\|ratio4=([0-9]+\.[0-9]{6})\|status=(pass|fail)$")
        summaries = [summary_pattern.fullmatch(line) for line in lines
                     if line.startswith("CAMPAIGN_COUNTER_SCALE_SUMMARY|")]
        passed = (all(cycle > 0 for cycle in cycles)
                  and contract["ratio2_min"] <= ratio2 <= contract["ratio2_max"]
                  and contract["ratio4_min"] <= ratio4 <= contract["ratio4_max"])
        if (len(summaries) != 1 or summaries[0] is None
                or abs(float(summaries[0].group(1)) - ratio2) > 0.000001
                or abs(float(summaries[0].group(2)) - ratio4) > 0.000001
                or (summaries[0].group(3) == "pass") != passed):
            raise ValueError("campaign counter-scale summary disagrees with measured work")
        return {"status": "counter-scale-pass" if passed else "counter-scale-fail",
                "timing_valid": passed, "hardware_cycle_semantics_verified": False,
                "counter_scale": {"iterations": contract["iterations"],
                                  "cycles": cycles, "ratio2": ratio2,
                                  "ratio4": ratio4,
                                  "status": "pass" if passed else "fail"},
                "case_results": [], "rows": [], "row_count": 0,
                "correctness_passed": True}
    elif kind == "strided":
        protocol_cases = variant["expected_protocol_cases"]
        result_prefix = ("SATURN_DIRECT_STRIDED_ENTRY_HOLDOUT" if
                         variant["strided_family"] == "entry" else "DIRECT_STRIDED_HOLDOUT")
        correct_lines = [f"{result_prefix}|case={case}|status=pass"
                         for case in protocol_cases]
        result_line = (f"{result_prefix}|result=complete|failed_cases=0"
                       if variant["strided_family"] == "entry" else
                       f"{result_prefix}|result=complete|failed_cases=0|sink=")
        if (not all(line in lines for line in correct_lines)
                or not any(line.startswith(result_line) for line in lines)
                or "ordered-fence=iorw" not in text):
            raise ValueError("campaign strided correctness or timing boundary is absent")
        header = ("kernel,trial,order,repetitions,raw_cycles,control_cycles,adjusted_cycles,"
                  "raw_cycles_per_call,control_cycles_per_call,adjusted_cycles_per_call")
        if header not in lines:
            raise ValueError("campaign strided CSV header differs from fixed protocol")
        parsed = []
        for line in lines[lines.index(header) + 1:]:
            fields = line.split(",")
            if len(fields) != 10:
                continue
            try:
                kernel, trial, order, reps = fields[:4]
                raw, control, adjusted = map(int, fields[4:7])
                raw_per_call, control_per_call, adjusted_per_call = map(float, fields[7:10])
            except ValueError as exc:
                raise ValueError("campaign strided CSV row is malformed") from exc
            repetitions = manifest["measurement"]["strided_calls"]
            if (raw <= 0 or control <= 0 or adjusted != raw - control
                    or int(reps) != repetitions
                    or any(not math.isfinite(value) for value in
                           (raw_per_call, control_per_call, adjusted_per_call))
                    or abs(raw_per_call - raw / repetitions) > 0.00051
                    or abs(control_per_call - control / repetitions) > 0.00051
                    or abs(adjusted_per_call - adjusted / repetitions) > 0.00051):
                raise ValueError("campaign strided row has invalid cycles or repetitions")
            parsed.append({"kernel": kernel, "trial": int(trial), "order": int(order),
                           "repetitions": int(reps), "raw_cycles": raw,
                           "control_cycles": control, "adjusted_cycles": adjusted,
                           "raw_cycles_per_call": raw_per_call})
        if len(parsed) != variant["expected_strided_rows"]:
            raise ValueError("campaign strided row count differs from fixed protocol")
        expected_rows = [(kernel, trial, trial & 1)
                         for trial in range(5) for kernel in protocol_cases]
        actual_rows = [(row["kernel"], row["trial"], row["order"]) for row in parsed]
        if actual_rows != expected_rows:
            raise ValueError("campaign strided CSV order differs from the fixed protocol")
        for case, kernel in variant["suite_cases"].items():
            selected = sorted((row for row in parsed if row["kernel"] == kernel),
                              key=lambda row: row["trial"])
            if len(selected) != 5 or [row["trial"] for row in selected] != list(range(5)):
                raise ValueError("campaign strided case lacks five fixed internal trials")
            cycles = sorted(row["raw_cycles"] for row in selected)
            records.append({"case": case, "raw_cycles": cycles[2],
                            "calls": selected[0]["repetitions"],
                            "observable": "strided-correctness-pass",
                            "correctness_passed": True, "trials": selected})
    else:
        raise ValueError("campaign variant kind is outside the fixed protocol")
    if {row["case"] for row in records} != set(variant["suite_cases"]):
        raise ValueError("campaign variant case set differs from fixed contract")
    return {"status": "correct-exploratory-cycles", "timing_valid": True,
            "hardware_cycle_semantics_verified": False, "correctness_passed": True,
            "case_results": records, "rows": records, "row_count": len(records)}


def validate_tracerv_test_output(text: str, manifest: dict) -> dict:
    """Validate fixed TracerV test-output beats and the expected retired-PC path."""
    trace = manifest["trace_transport"]
    if "\r" in text or not text.endswith("\n"):
        raise ValueError("TracerV test output has noncanonical line framing")
    lines = text.splitlines()
    # FireSim ClockInfo::file_header() prints the complete domain_name before
    # its frequency separator. For the accepted TracerV bridge that name is a
    # comma-joined list (for example,
    # "uart_clock,clock_1000.0MHz,harnessbinder_clock,reference").
    if not lines or not re.fullmatch(
            r"# Clock Domain: [^,\r\n]+(?:,[^,\r\n]+)*, Relative Frequency: "
            r"[0-9]+/[0-9]+ of Base Clock",
            lines[0]):
        raise ValueError("TracerV clock-domain header is missing or malformed")
    if len(lines) < 2 or any(not re.fullmatch(r"[0-9a-fA-F]{128}", line)
                             for line in lines[1:]):
        raise ValueError("TracerV test output has a malformed or truncated beat")
    pcs, cycles = [], []
    empty_tail_started = False
    for line in lines[1:]:
        # tracerv.cc writes word 7 through word 0; reverse to recover the
        # bridge's little-endian beat: cycle counter followed by seven slots.
        words = list(reversed([int(line[i:i + 16], 16)
                               for i in range(0, 128, 16)]))
        beat_pcs = []
        for word in words[1:]:
            if word & (1 << 63):
                beat_pcs.append(word & ((1 << 63) - 1))
        # The pinned stream reader writes whole 512-bit beats, including an
        # all-zero suffix after the hardware queue drains. Ignore only that
        # suffix. A zero beat in the middle could hide a dropped record.
        if not any(words):
            empty_tail_started = True
            continue
        if empty_tail_started:
            raise ValueError("TracerV zero-filled beat appears before the capture tail")
        cycles.append(words[0])
        pcs.extend(beat_pcs)
    if any(right < left for left, right in zip(cycles, cycles[1:])):
        raise ValueError("TracerV beat cycle counters moved backwards")
    symbols = trace["linked_symbol_addresses"]
    expected = [int(symbols[name], 0) for name in trace["expected_pc_symbols"]]
    forbidden = {int(symbols[name], 0) for name in trace["forbidden_pc_symbols"]}
    forbidden.add(int(symbols[trace["start_symbol"]], 0))
    if any(pc in forbidden for pc in pcs):
        raise ValueError("trace captured the arming trigger or a forbidden branch fallthrough")
    if pcs != expected or any(pcs.count(pc) != 1 for pc in expected):
        raise ValueError("captured retired-PC stream differs from the exact trigger-bounded path")
    return {"status": "retired-pc-sequence-passed", "beat_count": len(lines) - 1,
            "valid_pc_count": len(pcs), "expected_pc_sequence": expected,
            "trace_sha256": hashlib.sha256(text.encode()).hexdigest()}


def collect_tracerv_capture(stage: Path, destination: Path) -> dict:
    """Collect one exact trace file from a completed, admitted single-core run.

    The remote read is protected by the same worker lease as FireSim tasks and
    refuses an active simulator, stale trace file, symlink, or oversized file.
    The raw trace and receipt must be stored outside the repository.
    """
    stage = Path(stage).resolve()
    # Keep the destination lexical until every existing path component has
    # been checked. Calling resolve() first would erase evidence that a caller
    # traversed a symlink into a less private location.
    destination = Path(os.path.abspath(Path(destination)))
    plan = verify_stage(stage)
    workload_id = plan["identity"]["workload_id"]
    manifest = fixed_manifest(workload_id)
    if workload_id != "tracerv-transport-smoke-v1":
        raise ValueError("trace capture is restricted to the fixed TracerV smoke")
    repo_root = HERE.parents[3].resolve()
    if destination == repo_root or repo_root in destination.parents:
        raise ValueError("raw TracerV capture must be stored outside the repository")
    _reject_symlink_components(destination)
    image = _strict_json(stage / "image-receipt.json")
    completion_path = stage / "runworkload-completion.json"
    started_path = stage / "runworkload.started.json"
    completion, started = _strict_json(completion_path), _strict_json(started_path)
    if (image.get("image_id") != plan["image_id"]
            or completion.get("image_id") != plan["image_id"]
            or completion.get("task") != "runworkload"
            or completion.get("returncode") != 0
            or completion.get("worker_lease_held") is not True
            or started.get("image_id") != plan["image_id"]
            or started.get("worker_id") != plan["worker_id"]
            or not isinstance(started.get("started_at"), (int, float))
            or completion.get("finished_at", 0) < started["started_at"]):
        raise ValueError("trace collection receipts differ from the completed stage")
    site = verify_platform(
        Path(plan["platform_path"]),
        allowed_workload=stage_workload_allowlist(workload_id, plan["name"]))
    receipt_path = destination.with_name(destination.name + ".receipt.json")
    if destination.exists() or destination.is_symlink() or receipt_path.exists() or receipt_path.is_symlink():
        raise ValueError("trace capture output already exists")
    destination.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    if stat.S_IMODE(destination.parent.stat().st_mode) & 0o077:
        raise ValueError("private trace output directory must not be group/world accessible")
    capture_name = manifest["trace_transport"]["capture_filename"]
    if capture_name != "TRACEFILE-C0":
        raise ValueError("trace filename differs from the fixed single-core contract")
    remote_program = (
        "import os,stat,sys; from pathlib import Path; "
        "p=Path('/home/ubuntu/sim_slot_0/TRACEFILE-C0'); s=p.lstat(); "
        "(_ for _ in ()).throw(RuntimeError('trace file is not regular')) "
        "if not stat.S_ISREG(s.st_mode) else None; "
        "(_ for _ in ()).throw(RuntimeError('trace file exceeds fixed size limit')) "
        "if s.st_size > 16777216 else None; "
        "(_ for _ in ()).throw(RuntimeError('trace file predates this run')) "
        "if s.st_mtime < float(sys.argv[1])-5 else None; "
        "(_ for _ in ()).throw(RuntimeError('trace file postdates this task')) "
        "if s.st_mtime > float(sys.argv[2])+60 else None; "
        "sys.stdout.buffer.write(p.read_bytes())"
    )
    worker_script = ("if pgrep -x FireSim-f2 >/dev/null; then exit 23; fi; python3 -c "
                     + shlex.quote(remote_program) + " "
                     + shlex.quote(str(started["started_at"])) + " "
                     + shlex.quote(str(completion["finished_at"])))
    remote = "flock -n /home/ubuntu/rocket-runtime.lock sh -c " + shlex.quote(worker_script)
    with destination.open("xb") as output:
        try:
            subprocess.run(_ssh_args(site) + [remote], stdout=output, stderr=subprocess.PIPE,
                           check=True, timeout=120)
        except BaseException:
            destination.unlink(missing_ok=True)
            raise
    raw_hash = sha256(destination)
    record = {
        "schema": "saturn-tracerv-capture-v1", "workload_id": workload_id,
        "stage_name": plan["name"], "image_id": plan["image_id"],
        "worker_id": plan["worker_id"],
        "runworkload_started_sha256": sha256(started_path),
        "runworkload_completion_sha256": sha256(completion_path),
        "trace_filename": capture_name, "trace_sha256": raw_hash,
        "trace_bytes": destination.stat().st_size,
    }
    try:
        parsed = validate_tracerv_test_output(destination.read_text(encoding="ascii"), manifest)
    except (UnicodeDecodeError, ValueError) as exc:
        record.update(status="invalid-trace-preserved", validation_error=str(exc))
        with receipt_path.open("x", encoding="utf-8") as receipt:
            receipt.write(json.dumps(record, indent=2) + "\n")
        raise ValueError("raw trace was preserved but failed fixed validation") from exc
    if parsed["trace_sha256"] != raw_hash:
        raise ValueError("parsed trace digest differs from exact raw capture bytes")
    record.update(status="validated", validation=parsed)
    with receipt_path.open("x", encoding="utf-8") as receipt:
        receipt.write(json.dumps(record, indent=2) + "\n")
    return record


def _validate_integer_divrem_stdout(text: str, manifest: dict) -> dict:
    """Validate the fixed DIV/REM timing transcript, oracle and complete row matrix."""
    lines = text.splitlines()
    prefix = tuple(manifest["correctness"]["prefix_lines"])
    if len(lines) < len(prefix) + 1 or tuple(lines[:len(prefix)]) != prefix:
        raise ValueError("integer DIV/REM correctness/protocol header differs from fixed contract")
    if lines[-1] != "POST_ORACLE|pass":
        raise ValueError("integer DIV/REM post-timing oracle did not pass")
    measurement = manifest["measurement"]
    columns = tuple(measurement["csv_columns"])
    kernels = tuple(measurement["kernels"])
    trials = measurement["trials_per_kernel"]
    calls = measurement["calls_per_sample"]
    expected = []
    for sample in range(trials):
        for offset in range(len(kernels)):
            index = (offset + sample) % len(kernels)
            expected.append((kernels[index], sample, (sample + index) & 1))
    rows = list(csv.DictReader(lines[len(prefix) - 1:-1]))
    if len(rows) != len(expected):
        raise ValueError("integer DIV/REM row count differs from fixed protocol")
    normalized = []
    for row, (kernel, sample, order) in zip(rows, expected, strict=True):
        if set(row) != set(columns):
            raise ValueError("integer DIV/REM CSV columns differ from fixed contract")
        if (row["kernel"] != kernel or row["sample"] != str(sample)
                or row["order"] != str(order) or row["iters"] != str(calls)):
            raise ValueError("integer DIV/REM row order or configuration is invalid")
        try:
            raw = int(row["raw_cycles"])
            control = int(row["control_cycles"])
            adjusted = int(row["adjusted_cycles"])
        except (TypeError, ValueError) as exc:
            raise ValueError("integer DIV/REM cycle field is malformed") from exc
        if raw <= 0 or control <= 0 or adjusted != raw - control:
            raise ValueError("integer DIV/REM cycle arithmetic is inconsistent")
        normalized.append({"kernel": kernel, "sample": sample, "order": order,
                           "calls": calls, "raw_cycles": raw,
                           "control_cycles": control, "adjusted_cycles": adjusted})
    return {"correctness_line": prefix[0], "post_oracle": True,
            "rows": normalized, "row_count": len(normalized),
            "raw_cycles_primary": True, "adjusted_cycles_diagnostic_only": True}


def _validate_integer_divrem_v2_stdout(text: str, manifest: dict,
                                       selector: str | None) -> dict:
    """Validate the ordered-counter, readback, two-input DIV/REM protocol."""
    if selector not in manifest["variants"]:
        raise ValueError("DIV/REM v2 result is missing its fixed role selector")
    variant = manifest["variants"][selector]
    n = variant["trip_count"]
    measurement = manifest["measurement"]
    correctness = manifest["correctness"]
    lines = text.splitlines()
    expected_initial = correctness["initial_stdout_by_trip_count"][str(n)]
    if len(lines) < 5 or lines[0] != expected_initial:
        raise ValueError("DIV/REM v2 initial correctness banner differs from contract")

    counter = re.fullmatch(
        r"COUNTER_SCALE\|iterations=([0-9]+),([0-9]+)"
        r"\|cycles=([0-9]+),([0-9]+)"
        r"\|checksum=([0-9a-f]{16}),([0-9a-f]{16})\|(pass|fail)",
        lines[1])
    if not counter:
        raise ValueError("DIV/REM v2 counter-scaling receipt is malformed")
    iterations_a, iterations_b, cycles_a, cycles_b = map(
        int, counter.groups()[:4])
    checksum_a, checksum_b, counter_status = counter.groups()[4:]
    check = measurement["counter_scale_check"]
    expected_checksums = check["expected_checksums"]
    if (iterations_a != check["iterations"][0]
            or iterations_b != check["iterations"][1]
            or checksum_a != expected_checksums[0]
            or checksum_b != expected_checksums[1]
            or cycles_a <= 0 or cycles_b <= 0):
        raise ValueError("target rdcycle known-work receipt is invalid")

    ratio_pass = 2 * cycles_b >= 3 * cycles_a and 2 * cycles_b <= 5 * cycles_a
    if counter_status != ("pass" if ratio_pass else "fail"):
        raise ValueError("target rdcycle scaling status contradicts measured cycles")
    if not ratio_pass:
        # A failed target sanity gate is a valid, correctness-only outcome. Keep
        # the guest result and clean shutdown while ensuring no timing rows can
        # be interpreted or compared.
        if (lines[2:]
                != ["MODE_PRECHECK|small|pass",
                    "MODE_PRECHECK|full-width|pass",
                    "COUNTER_GATE|fail|timing=not-run",
                    "POST_ORACLE|pass"]):
            raise ValueError("failed counter gate did not skip timing cleanly")
        return {"correctness_line": expected_initial, "trip_count": n,
                "post_oracle": True, "mode_checksums": {},
                "counter_scale": {"iterations": [iterations_a, iterations_b],
                                  "cycles": [cycles_a, cycles_b],
                                  "status": "fail"},
                "timing_valid": False, "rows": [], "row_count": 0,
                "raw_cycles_primary": False,
                "adjusted_cycles_diagnostic_only": True}

    header = ",".join(measurement["csv_columns"])
    if (lines[2] != f"PASS integer-divrem-cycle-v2,N={n}"
            or lines[3] != header):
        raise ValueError("DIV/REM v2 fixed timing header differs from contract")

    modes = measurement["modes"]
    kernels = measurement["kernels"]
    trials = measurement["trials_per_kernel_per_mode"]
    calls = variant["calls_per_sample"]
    expected_checksums = correctness["mode_checksums_by_trip_count"][str(n)]
    columns = tuple(measurement["csv_columns"])
    normalized = []
    mode_checksums = {}
    row_index = 4
    for mode_index, mode in enumerate(modes):
        oracle = f"MODE_ORACLE|{mode}|pass|checksum={expected_checksums[mode]}"
        if row_index >= len(lines) or lines[row_index] != oracle:
            raise ValueError("DIV/REM v2 mode input oracle differs from contract")
        mode_checksums[mode] = expected_checksums[mode]
        row_index += 1
        expected_rows = []
        for sample in range(trials):
            for offset in range(len(kernels)):
                index = (offset + sample) % len(kernels)
                expected_rows.append((mode, kernels[index], sample,
                                      (sample + index + mode_index) & 1))
        row_lines = lines[row_index:row_index + len(expected_rows)]
        if len(row_lines) != len(expected_rows):
            raise ValueError("DIV/REM v2 row count differs from contract")
        rows = list(csv.DictReader([header, *row_lines]))
        if len(rows) != len(expected_rows):
            raise ValueError("DIV/REM v2 CSV parse failed")
        for row, (expected_mode, kernel, sample, order) in zip(
                rows, expected_rows, strict=True):
            if set(row) != set(columns):
                raise ValueError("DIV/REM v2 CSV columns differ from contract")
            if (row["mode"] != expected_mode or row["kernel"] != kernel
                    or row["sample"] != str(sample) or row["order"] != str(order)
                    or row["iters"] != str(calls)):
                raise ValueError("DIV/REM v2 row order/configuration is invalid")
            try:
                raw = int(row["raw_cycles"])
                control = int(row["control_cycles"])
                adjusted = int(row["adjusted_cycles"])
            except (TypeError, ValueError) as exc:
                raise ValueError("DIV/REM v2 cycle field is malformed") from exc
            if raw <= 0 or control <= 0 or adjusted != raw - control:
                raise ValueError("DIV/REM v2 cycle arithmetic is inconsistent")
            normalized.append({"mode": expected_mode, "kernel": kernel,
                               "sample": sample, "order": order,
                               "calls": calls, "raw_cycles": raw,
                               "control_cycles": control,
                               "adjusted_cycles": adjusted})
        row_index += len(expected_rows)
        post = f"MODE_POST_ORACLE|{mode}|pass|checksum={expected_checksums[mode]}"
        if row_index >= len(lines) or lines[row_index] != post:
            raise ValueError("DIV/REM v2 post-timing oracle differs from contract")
        row_index += 1
    if row_index != len(lines) - 1 or lines[row_index] != "POST_ORACLE|pass":
        raise ValueError("DIV/REM v2 completion/oracle trailer differs from contract")
    return {"correctness_line": expected_initial, "trip_count": n,
            "post_oracle": True, "mode_checksums": mode_checksums,
            "counter_scale": {"iterations": [iterations_a, iterations_b],
                              "cycles": [cycles_a, cycles_b],
                              "status": counter_status},
            "timing_valid": True, "rows": normalized,
            "row_count": len(normalized),
            "raw_cycles_primary": True,
            "adjusted_cycles_diagnostic_only": True}


def _validate_arithmetic_boundary_stdout(text: str, manifest: dict) -> dict:
    """Validate the fixed arithmetic-kernel timing transcript and row order."""
    lines = text.splitlines()
    prefix = tuple(manifest["correctness"]["prefix_lines"])
    if len(lines) < len(prefix) or tuple(lines[:len(prefix)]) != prefix:
        raise ValueError("arithmetic correctness/protocol header differs from fixed contract")
    measurement = manifest["measurement"]
    columns = tuple(measurement["csv_columns"])
    rows = list(csv.DictReader(lines[len(prefix) - 1:]))
    kernels = tuple(measurement["kernels"])
    trials = measurement["trials_per_kernel"]
    calls = measurement["calls_per_sample"]
    expected = []
    for sample in range(trials):
        for offset in range(len(kernels)):
            kernel_index = (offset + sample) % len(kernels)
            expected.append((kernels[kernel_index], sample,
                             (sample + kernel_index) & 1))
    if len(rows) != len(expected):
        raise ValueError("arithmetic timing row count differs from fixed protocol")
    normalized = []
    for row, (kernel, sample, order) in zip(rows, expected, strict=True):
        if set(row) != set(columns):
            raise ValueError("arithmetic timing CSV columns differ from fixed protocol")
        if (row["kernel"] != kernel or row["sample"] != str(sample)
                or row["order"] != str(order) or row["iters"] != str(calls)):
            raise ValueError("arithmetic timing row order or configuration is invalid")
        try:
            raw = int(row["raw_cycles"])
            control = int(row["control_cycles"])
            adjusted = int(row["adjusted_cycles"])
        except (TypeError, ValueError) as exc:
            raise ValueError("arithmetic cycle field is malformed") from exc
        if raw <= 0 or control <= 0 or adjusted != raw - control:
            raise ValueError("arithmetic cycle arithmetic is inconsistent")
        normalized.append({"kernel": kernel, "sample": sample, "order": order,
                           "calls": calls, "raw_cycles": raw,
                           "control_cycles": control, "adjusted_cycles": adjusted})
    return {"correctness_line": prefix[0], "rows": normalized,
            "row_count": len(normalized), "raw_cycles_primary": True,
            "adjusted_cycles_diagnostic_only": True}


def _validate_s114_bounded_stdout(text: str, manifest: dict) -> dict:
    """Validate bounded s114 oracle rows and a role-local counter-scale gate."""
    correctness = manifest["correctness"]
    measurement = manifest["measurement"]
    lines = text.splitlines()
    cursor = 0

    def take():
        nonlocal cursor
        if cursor >= len(lines):
            raise ValueError("s114 bounded transcript ended early")
        value = lines[cursor]
        cursor += 1
        return value

    if take() != "SATURN_S114_PROGRESS|phase=main-entry":
        raise ValueError("s114 bounded main-entry marker is missing")
    gate_cycles = []
    for expected_count in measurement["counter_scale_work"]:
        match = re.fullmatch(
            r"SATURN_S114_COUNTER_SCALE\|work=([0-9]+)\|cycles=([0-9]+)", take())
        if not match or int(match.group(1)) != expected_count:
            raise ValueError("s114 bounded counter-scale rows differ from contract")
        gate_cycles.append(int(match.group(2)))
    if not all(gate_cycles):
        ratio = None
        timing_valid = False
        if take() != "SATURN_S114_COUNTER_SCALE_FAIL|zero-delta":
            raise ValueError("s114 bounded zero-cycle counter gate marker is invalid")
    else:
        ratio_match = re.fullmatch(
            r"SATURN_S114_COUNTER_SCALE_RATIO\|([0-9]+\.[0-9]{6})", take())
        if not ratio_match:
            raise ValueError("s114 bounded counter-scale ratio is malformed")
        ratio = float(ratio_match.group(1))
        ratio_expected = gate_cycles[1] / gate_cycles[0]
        if abs(ratio - ratio_expected) > 0.000002:
            raise ValueError("s114 bounded counter-scale ratio disagrees with raw cycles")
        timing_valid = (measurement["counter_scale_ratio_min"] <= ratio
                        <= measurement["counter_scale_ratio_max"])
        if take() != ("SATURN_S114_COUNTER_SCALE_PASS" if timing_valid
                      else "SATURN_S114_COUNTER_SCALE_FAIL|ratio"):
            raise ValueError("s114 bounded counter-scale gate marker disagrees with ratio")

    rows = []
    for n in measurement["outer_limits"]:
        repetitions = measurement["repetitions_by_outer_limit"][str(n)]
        for trial in range(measurement["trials"]):
            if take() != f"SATURN_S114_PROGRESS|phase=kernel-start|n={n}|trial={trial}":
                raise ValueError("s114 bounded kernel-start rows are missing or out of order")
            result = re.fullmatch(
                r"SATURN_S114_BOUNDED_RESULT\|n=([0-9]+)\|trial=([0-9]+)"
                r"\|repetitions=([0-9]+)\|checksum=([0-9a-f]{16})", take())
            if (not result or tuple(map(int, result.group(1, 2, 3)))
                    != (n, trial, repetitions)):
                raise ValueError("s114 bounded correctness result differs from contract")
            row = {"n": n, "trial": trial, "repetitions": repetitions,
                   "checksum": result.group(4)}
            if timing_valid:
                timed = re.fullmatch(
                    r"SATURN_S114_BOUNDED_CYCLE\|n=([0-9]+)\|trial=([0-9]+)"
                    r"\|repetitions=([0-9]+)\|cycles=([0-9]+)", take())
                if (not timed or tuple(map(int, timed.group(1, 2, 3)))
                        != (n, trial, repetitions) or int(timed.group(4)) <= 0):
                    raise ValueError("s114 bounded target-cycle row is malformed")
                row["cycles"] = int(timed.group(4))
            rows.append(row)
    final = re.fullmatch(
        r"SATURN_S114_BOUNDED_PASS\|timing_valid=([01])\|checksum=([0-9a-f]{16})",
        take())
    if (not final or bool(int(final.group(1))) != timing_valid
            or final.group(2) != rows[-1]["checksum"] or cursor != len(lines)):
        raise ValueError("s114 bounded completion marker/checksum is invalid")
    return {"counter_scale_cycles": gate_cycles, "counter_scale_ratio": ratio,
            "timing_valid": timing_valid, "rows": rows, "row_count": len(rows),
            "correctness_passed": True, "raw_cycles_primary": True,
            "hardware_cycle_semantics_verified": False}



def _validate_tsvc2_portable_s000_stdout(text: str, manifest: dict,
                                         selector: str | None = None) -> dict:
    """Validate standalone portable-C s000 and its post-timing full-array oracle."""
    if selector != "s000":
        raise ValueError("portable TSVC result selector differs from fixed s000")
    lines = text.splitlines()
    if len(lines) != 1:
        raise ValueError("portable TSVC guest stdout must contain exactly one result record")
    match = re.fullmatch(
        r"TSVC_PORTABLE_RESULT\|kernel=s000\|cycles=([1-9][0-9]*)"
        r"\|checksum=([-+0-9a-fA-Fx.pP]+)\|actual_fnv=([0-9a-f]{16})"
        r"\|expected_fnv=([0-9a-f]{16})\|mismatches=([0-9]+)", lines[0])
    if not match:
        raise ValueError("portable TSVC result record is malformed")
    cycles = int(match.group(1))
    try:
        checksum = float.fromhex(match.group(2))
    except ValueError as exc:
        raise ValueError("portable TSVC checksum is not a hexadecimal float") from exc
    actual, expected, mismatch_count = match.group(3), match.group(4), int(match.group(5))
    oracle = manifest["correctness"]["full_array_fnv1a64"]
    if (not math.isfinite(checksum) or mismatch_count != 0
            or actual != expected or actual != oracle):
        raise ValueError("portable TSVC full-array oracle failed")
    return {"status": "correct-exploratory-cycles", "selector": "s000",
            "cycles": cycles, "timing_valid": False,
            "hardware_cycle_semantics_verified": False,
            "checksum": match.group(2), "output_hash": actual,
            "expected_output_hash": oracle, "mismatches": mismatch_count,
            "rows": [], "row_count": 0}


def _validate_tsvc_original_stdout(text: str, manifest: dict,
                                   selector: str | None = None) -> dict:
    """Validate one fixed original portable-C kernel and its full-array oracle."""
    kernel = manifest["dimensions"]["kernel"]
    if selector != kernel:
        raise ValueError("original TSVC result selector differs from fixed kernel")
    lines = text.splitlines()
    if len(lines) != 1:
        raise ValueError("original TSVC guest stdout must contain exactly one result record")
    match = re.fullmatch(
        rf"TSVC_ORIGINAL_RESULT\|kernel={re.escape(kernel)}\|cycles=([1-9][0-9]*)"
        r"\|actual_fnv=([0-9a-f]{16})\|expected_fnv=([0-9a-f]{16})"
        r"\|mismatches=([0-9]+)", lines[0])
    if not match:
        raise ValueError("original TSVC result record is malformed")
    actual, expected, mismatch_count = match.group(2), match.group(3), int(match.group(4))
    oracle = manifest["correctness"]["full_array_fnv1a64"]
    if mismatch_count != 0 or actual != expected or actual != oracle:
        raise ValueError("original TSVC full-array oracle failed")
    return {"status": "correct-exploratory-cycles", "selector": kernel,
            "cycles": int(match.group(1)), "timing_valid": False,
            "hardware_cycle_semantics_verified": False,
            "output_hash": actual, "expected_output_hash": oracle,
            "mismatches": mismatch_count, "rows": [], "row_count": 0}


def _validate_tsvc_original_s2102_scale_stdout(text: str, manifest: dict,
                                               selector: str | None = None,
                                               expected_hash: str | None = None) -> dict:
    """Preserve s2102 scale rows and fail closed on inconsistent scale gates."""
    if selector != "s2102":
        raise ValueError("s2102 scale result selector differs from the fixed contract")
    lines = text.splitlines()
    expected_sweeps = manifest["dimensions"]["sweep_counts"]
    if len(lines) != len(expected_sweeps) + 1:
        raise ValueError("s2102 scale output has missing or extra records")
    oracle = expected_hash or manifest["correctness"]["full_array_fnv1a64"]
    row_pattern = re.compile(
        r"^TSVC_ORIGINAL_SCALE_RESULT\|kernel=s2102\|sweeps=([0-9]+)"
        r"\|cycles=([1-9][0-9]*)\|actual_fnv=([0-9a-f]{16})"
        r"\|expected_fnv=([0-9a-f]{16})\|mismatches=([0-9]+)$")
    cycles, hashes = [], []
    for expected_sweep, line in zip(expected_sweeps, lines[:-1]):
        match = row_pattern.fullmatch(line)
        if not match or int(match.group(1)) != expected_sweep:
            raise ValueError("s2102 scale row is malformed or out of fixed order")
        actual, expected, mismatches = match.group(3), match.group(4), int(match.group(5))
        if actual != oracle or expected != oracle or mismatches != 0:
            raise ValueError("s2102 full-matrix scale oracle failed")
        cycles.append(int(match.group(2)))
        hashes.append(actual)

    gate = manifest["measurement"]["counter_scale"]
    summary = re.fullmatch(
        r"TSVC_COUNTER_SCALE\|kernel=s2102\|sweeps=([0-9]+,[0-9]+,[0-9]+)"
        r"\|cycles=([1-9][0-9]*),([1-9][0-9]*),([1-9][0-9]*)\|gate=(pass|fail)$",
        lines[-1])
    if (not summary or [int(v) for v in summary.group(1).split(",")] != expected_sweeps
            or [int(summary.group(i)) for i in (2, 3, 4)] != cycles):
        raise ValueError("s2102 counter-scale summary differs from its detailed rows")
    ratios = [cycles[1] / cycles[0], cycles[2] / cycles[1], cycles[2] / cycles[0]]
    bounds = ((gate["doubling_ratio_min"], gate["doubling_ratio_max"]),
              (gate["doubling_ratio_min"], gate["doubling_ratio_max"]),
              (gate["quadrupling_ratio_min"], gate["quadrupling_ratio_max"]))
    computed_pass = all(low <= ratio <= high
                        for ratio, (low, high) in zip(ratios, bounds))
    reported_pass = summary.group(5) == "pass"
    if computed_pass != reported_pass:
        raise ValueError("s2102 counter-scale gate disagrees with its cycle ratios")
    return {
        "status": ("correct-counter-scale-pass" if reported_pass
                   else "correct-counter-scale-fail"),
        "selector": "s2102", "cycles_by_sweeps": dict(zip(expected_sweeps, cycles)),
        "counter_scale": {"sweeps": expected_sweeps, "cycles": cycles,
                          "ratios": ratios, "status": "pass" if reported_pass else "fail"},
        "timing_valid": False, "hardware_cycle_semantics_verified": False,
        "output_hash": oracle, "expected_output_hash": oracle,
        "mismatches": 0, "rows": [], "row_count": 0,
    }


def _validate_tsvc_original_reduction_stdout(text: str, manifest: dict,
                                             selector: str | None = None) -> dict:
    """Validate the original s31111 scalar-result oracle without requiring bit identity."""
    kernel = manifest["dimensions"]["kernel"]
    if selector != kernel:
        raise ValueError("original TSVC reduction selector differs from fixed kernel")
    lines = text.splitlines()
    if len(lines) != 1:
        raise ValueError("original TSVC reduction stdout must contain one result record")
    match = re.fullmatch(
        rf"TSVC_ORIGINAL_RESULT\|kernel={re.escape(kernel)}\|cycles=([1-9][0-9]*)"
        r"\|actual=([-+]?0x[0-9a-f]+(?:\.[0-9a-f]*)?p[-+]?[0-9]+)"
        r"\|expected=([-+]?0x[0-9a-f]+(?:\.[0-9a-f]*)?p[-+]?[0-9]+)"
        r"\|input_fnv=([0-9a-f]{16})\|mismatches=([0-9]+)", lines[0])
    if not match:
        raise ValueError("original TSVC reduction result record is malformed")
    try:
        actual, emitted_expected = float.fromhex(match.group(2)), float.fromhex(match.group(3))
        reference = float.fromhex(manifest["correctness"]["reference_result_hex"])
    except (TypeError, ValueError) as exc:
        raise ValueError("original TSVC reduction result is not a valid hex float") from exc
    tolerance = manifest["correctness"]["relative_tolerance"]
    input_hash = match.group(4)
    if (not math.isfinite(actual) or not math.isfinite(emitted_expected)
            or input_hash != manifest["correctness"]["input_fnv1a64"]
            or int(match.group(5)) != 0
            or not math.isclose(emitted_expected, reference, rel_tol=tolerance, abs_tol=tolerance)
            or not math.isclose(actual, reference, rel_tol=tolerance, abs_tol=tolerance)):
        raise ValueError("original TSVC reduction oracle failed")
    return {"status": "correct-exploratory-cycles", "selector": kernel,
            "cycles": int(match.group(1)), "timing_valid": False,
            "hardware_cycle_semantics_verified": False,
            "actual_value": actual, "expected_value": emitted_expected,
            "reference_value": reference, "input_fnv1a64": input_hash,
            "mismatches": 0, "rows": [], "row_count": 0}


def _validate_tsvc_original_reduction_roles(manifest: dict, results: dict) -> dict:
    """Require every fixed reduction role to match the same input and scalar oracle."""
    reference = float.fromhex(manifest["correctness"]["reference_result_hex"])
    tolerance = manifest["correctness"]["relative_tolerance"]
    if (set(results) != set(manifest["variants"])
            or len({record["input_fnv1a64"] for record in results.values()}) != 1
            or {record["input_fnv1a64"] for record in results.values()}
            != {manifest["correctness"]["input_fnv1a64"]}
            or not all(math.isclose(record["actual_value"], reference,
                                    rel_tol=tolerance, abs_tol=tolerance)
                       and math.isclose(record["reference_value"], reference,
                                        rel_tol=tolerance, abs_tol=tolerance)
                       for record in results.values())):
        raise ValueError("original TSVC reduction roles disagree with fixed oracle")
    return {
        "status": "correct-exploratory-cycles",
        "roles": list(results),
        "timing_valid": False,
        "note": "One target invocation per role; scalar reduction tolerance validated, but cycle semantics and repeatability are not validated.",
    }


def _validate_tsvc_original_batch_stdout(text: str, manifest: dict,
                                         selector: str | None = None) -> dict:
    """Validate one standalone original-C kernel/role in the fixed batch."""
    if selector not in manifest["variants"]:
        raise ValueError("portable TSVC batch selector is outside the fixed variant set")
    variant = manifest["variants"][selector]
    kernel = variant["kernel"]
    if variant["role"] not in manifest["correctness"]["role_sets"][kernel]:
        raise ValueError("portable TSVC batch role is not admitted for its kernel")
    lines = text.splitlines()
    if len(lines) != 1:
        raise ValueError("portable TSVC batch stdout must contain one result record")
    match = re.fullmatch(
        rf"TSVC_ORIGINAL_RESULT\|kernel={re.escape(kernel)}\|cycles=([1-9][0-9]*)"
        r"\|actual_fnv=([0-9a-f]{16})\|expected_fnv=([0-9a-f]{16})"
        r"\|mismatches=([0-9]+)", lines[0])
    if not match:
        raise ValueError("portable TSVC batch result record is malformed")
    actual, expected, mismatches = match.group(2), match.group(3), int(match.group(4))
    oracle = manifest["correctness"]["full_array_fnv1a64_by_kernel"][kernel]
    if mismatches or actual != expected or actual != oracle:
        raise ValueError("portable TSVC batch full-array oracle failed")
    return {"status": "correct-exploratory-cycles", "kernel": kernel,
            "role": variant["role"], "cycles": int(match.group(1)),
            "timing_valid": False, "hardware_cycle_semantics_verified": False,
            "output_hash": actual, "expected_output_hash": oracle,
            "mismatches": mismatches, "rows": [], "row_count": 0}

def _validate_tsvc_stdout(text: str, manifest: dict, selector: str | None = None) -> dict:
    """Accept one selected TSVC timing row and its fixed post-timing oracle."""
    lines = text.splitlines()
    expected_selector = selector or manifest["correctness"]["selector"]
    if manifest["workload_id"] == "tsvc-s31111-cycle-v1":
        return _validate_s31111_stdout(lines, manifest, expected_selector)
    accepted_selectors = (
        {"s116", "s116_ref"} if manifest["workload_id"] == "tsvc-s116-cycle-v1"
        else {"s2102"})
    if expected_selector not in accepted_selectors:
        raise ValueError("TSVC selector is outside the fixed workload contract")
    escaped = re.escape(expected_selector)
    rows = [line for line in lines if re.fullmatch(
        r"\s*" + escaped + r"\s*\|\s*[0-9]+\s*\|\s*[-+0-9.eE]+\s*\|\s*[-+0-9a-fA-Fx.pP]+\s*", line)]
    if len(rows) != 1:
        raise ValueError("TSVC output must contain exactly one selected timing row")
    fields = [field.strip() for field in rows[0].split("|")]
    if len(fields) != 4 or fields[0] != expected_selector or not fields[1].isdigit():
        raise ValueError("TSVC selector or cycle count is malformed")
    cycles = int(fields[1])
    if cycles <= 0:
        raise ValueError("TSVC target cycle count must be positive")
    try:
        checksum = float(fields[2])
        hex_checksum = float.fromhex(fields[3])
    except ValueError as exc:
        raise ValueError("TSVC checksum is malformed") from exc
    if (not math.isfinite(checksum) or not math.isfinite(hex_checksum)
            or not math.isclose(checksum, hex_checksum, rel_tol=1e-7, abs_tol=1e-12)):
        raise ValueError("TSVC decimal and hexadecimal checksums disagree")
    if manifest["workload_id"] == "tsvc-s2102-cycle-v1":
        if checksum != manifest["correctness"]["expected_sum"]:
            raise ValueError("s2102 full-matrix sum differs from the fixed oracle")
        hashes = re.findall(r"^OUTPUT_HASH\|([^|\n]+)\|([0-9a-f]{16})$", text,
                            re.MULTILINE)
        if len(hashes) != 1 or hashes[0][0] != expected_selector:
            raise ValueError("s2102 output must contain one full-matrix hash")
        if hashes[0][1] != manifest["correctness"]["expected_output_hash"]:
            raise ValueError("s2102 full-matrix hash differs from the fixed identity oracle")
        return {"selector": expected_selector, "cycle_delta": cycles,
                "counter": "rdcycle", "checksum": fields[2],
                "hex_checksum": fields[3], "checksum_value": checksum,
                "output_hash": hashes[0][1],
                "row_count": 1, "raw_cycles_primary": True}
    hashes = re.findall(r"^OUTPUT_HASH\|([^|\n]+)\|([0-9a-f]{16})$", text, re.MULTILINE)
    if len(hashes) != 1 or hashes[0][0] != expected_selector:
        raise ValueError("TSVC output must contain exactly one matching output hash")
    return {"selector": expected_selector, "raw_cycles": cycles,
            "checksum": fields[2], "hex_checksum": fields[3],
            "output_hash": hashes[0][1], "checksum_value": checksum, "row_count": 1,
            "raw_cycles_primary": True}


def _validate_tsvc_validation_batch_stdout(text: str, manifest: dict,
                                           variant_name: str | None) -> dict:
    """Validate one fixed original TSVC kernel/reference process pair."""
    if variant_name not in manifest["variants"]:
        raise ValueError("TSVC batch output requires an exact role/kernel variant")
    kernel = manifest["variants"][variant_name]["kernel"]
    expected_names = (kernel, kernel + "_ref")
    pattern = re.compile(
        r"^\s*(s[0-9]+(?:_ref)?)\s*\|\s*([0-9]+)\s*\|\s*"
        r"([-+0-9.eE]+)\s*\|\s*([-+0-9a-fA-Fx.pP]+)\s*$")
    rows = []
    for line in text.splitlines():
        match = pattern.fullmatch(line)
        if not match:
            continue
        name, cycle_text, decimal_text, hex_text = match.groups()
        if name not in expected_names or int(cycle_text) <= 0:
            raise ValueError("TSVC batch emitted an unexpected row or nonpositive cycle field")
        try:
            decimal_value = float(decimal_text)
            hex_value = float.fromhex(hex_text)
        except ValueError as exc:
            raise ValueError("TSVC batch checksum is malformed") from exc
        if (not math.isfinite(decimal_value) or not math.isfinite(hex_value)
                or not math.isclose(decimal_value, hex_value,
                                    rel_tol=1e-7, abs_tol=1e-12)):
            raise ValueError("TSVC batch decimal and hexadecimal checksums disagree")
        rows.append({"selector": name, "raw_cycles": int(cycle_text),
                     "checksum": decimal_text, "hex_checksum": hex_text,
                     "checksum_value": hex_value})
    if [row["selector"] for row in rows] != list(expected_names):
        raise ValueError("TSVC batch must emit exactly the selected kernel and reference in order")
    if rows[0]["hex_checksum"] != rows[1]["hex_checksum"]:
        raise ValueError("TSVC primary and explicit-reference checksums differ")
    expected_checksum = manifest["correctness"]["expected_checksums_by_role"][
        manifest["variants"][variant_name]["role"]][kernel]
    if rows[0]["hex_checksum"] != expected_checksum:
        raise ValueError("TSVC primary/reference checksums differ from the fixed oracle")
    return {"kernel": kernel, "rows": rows, "row_count": len(rows),
            "checksums": {row["selector"]: row["hex_checksum"] for row in rows},
            "timing_valid": False, "raw_cycles_primary": True,
            "hardware_cycle_semantics_verified": False}


def _validate_tsvc_validation_batch_groups(manifest: dict,
                                           results: dict[str, dict]) -> dict[str, dict]:
    """Validate role-pinned TSVC checksums and bounded cross-role drift."""
    roles = manifest["correctness"]["roles"]
    kernels = manifest["correctness"]["kernels"]
    expected = manifest["correctness"]["expected_checksums_by_role"]
    tolerance = manifest["correctness"]["cross_role_relative_tolerance"]
    groups = {}
    for kernel in kernels:
        records = {role: results[f"{role}_{kernel}"] for role in roles}
        primary = [float.fromhex(records[role]["checksums"][kernel]) for role in roles]
        references = [float.fromhex(records[role]["checksums"][kernel + "_ref"])
                      for role in roles]
        for role in roles:
            if (records[role]["checksums"][kernel] != expected[role][kernel]
                    or records[role]["checksums"][kernel + "_ref"] != expected[role][kernel]):
                raise ValueError(f"TSVC {kernel} {role} checksum differs from its frozen oracle")
        reference = primary[0]
        if (not all(math.isclose(value, reference, rel_tol=tolerance, abs_tol=1e-12)
                    for value in primary[1:])
                or not all(math.isclose(value, reference, rel_tol=tolerance, abs_tol=1e-12)
                           for value in references)):
            raise ValueError(f"TSVC {kernel} cross-role checksum exceeds tolerance")
        groups[kernel] = {
            "status": "correctness-passed-exploratory-cycles",
            "roles": list(roles), "reference_matched": True,
            "cross_role_checksum_matched": False,
            "cross_role_checksum_within_tolerance": tolerance,
            "timing_validated": False,
        }
    return groups


def _validate_s114_stdout(text: str, manifest: dict,
                          selector: str | None = None) -> dict:
    """Validate s114 correctness and independently gate its one target-cycle row."""
    correctness = manifest["correctness"]
    selected = selector or correctness["selector"]
    if selected != correctness["selector"]:
        raise ValueError("s114 selector differs from the fixed contract")
    lines = text.splitlines()
    loop_lines = [line for line in lines if line.startswith("num_loops = ")]
    expected_loops = correctness["expected_num_loops"]
    loop_pattern = re.compile(r"^num_loops = ([0-9]+) \(([0-9]+)/([0-9]+) ref\)$")
    loop_match = loop_pattern.fullmatch(loop_lines[0]) if len(loop_lines) == 1 else None
    if (loop_match is None or int(loop_match.group(1)) != expected_loops
            or int(loop_match.group(2)) * 2 != expected_loops
            or loop_match.group(2) != loop_match.group(3)):
        raise ValueError("s114/reference selector invocation count differs from contract")
    scale_pattern = re.compile(
        r"^COUNTER_SCALE\|iterations=([0-9]+),([0-9]+)\|cycles=([0-9]+),([0-9]+)"
        r"\|checksum=([0-9a-f]{16}),([0-9a-f]{16})\|(pass|fail)$")
    scale_lines = [line for line in lines if line.startswith("COUNTER_SCALE|")]
    scale_matches = [scale_pattern.fullmatch(line) for line in scale_lines]
    if len(scale_matches) != 1 or scale_matches[0] is None:
        raise ValueError("s114 must report exactly one counter-scale gate")
    scale = scale_matches[0]
    iterations = [int(scale.group(1)), int(scale.group(2))]
    cycles = [int(scale.group(3)), int(scale.group(4))]
    checksums = [scale.group(5), scale.group(6)]
    expected_iterations = manifest["measurement"]["counter_scale"]["iterations"]
    expected_checksums = manifest["measurement"]["counter_scale"]["expected_checksums"]
    if iterations != expected_iterations or checksums != expected_checksums:
        raise ValueError("s114 counter-scale work/checksums differ from the fixed program")
    ratio = cycles[1] / cycles[0] if cycles[0] else 0.0
    limits = manifest["measurement"]["counter_scale"]
    ratio_pass = (cycles[0] > 0 and limits["ratio_min"] <= ratio <= limits["ratio_max"])
    scale_pass = scale.group(7) == "pass"
    if scale_pass != ratio_pass:
        raise ValueError("s114 counter-scale status disagrees with its cycle ratio")
    gate_lines = [line for line in lines if line.startswith("COUNTER_GATE|")]
    expected_gate = ("COUNTER_GATE|pass|timing=enabled" if scale_pass else
                     "COUNTER_GATE|fail|timing=not-run")
    if gate_lines != [expected_gate]:
        raise ValueError("s114 timing gate marker is missing, duplicated, or inconsistent")

    row_pattern = re.compile(
        r"^\s*(s114|s114_ref)\s*\|\s*([0-9]+)\s*\|\s*([-+0-9.eE]+)"
        r"\s*\|\s*([-+0-9a-fA-Fx.pP]+)\s*$")
    rows = {}
    candidate_rows = [line for line in lines
                      if re.match(r"^\s*(?:s114|s114_ref)\s*\|", line)]
    for line in lines:
        match = row_pattern.fullmatch(line)
        if match:
            name = match.group(1)
            if name in rows:
                raise ValueError("s114 output contains a duplicate timing row")
            rows[name] = match.groups()[1:]
    not_timed_lines = [line for line in lines if "NOT_TIMED|" in line]
    not_timed_pattern = re.compile(
        r"^\s*(s114|s114_ref)\s*\|\s*NOT_TIMED\|(s114|s114_ref)\s*$")
    not_timed = [not_timed_pattern.fullmatch(line) for line in not_timed_lines]
    if any(match is None or match.group(1) != match.group(2) for match in not_timed):
        raise ValueError("s114 NOT_TIMED marker is malformed or mislabeled")
    hash_lines = [line for line in lines if line.startswith("FULL_ARRAY_FNV1A|")]
    hash_pattern = re.compile(r"^FULL_ARRAY_FNV1A\|(s114|s114_ref)\|([0-9a-f]{16})$")
    hash_matches = [hash_pattern.fullmatch(line) for line in hash_lines]
    if any(match is None for match in hash_matches):
        raise ValueError("s114 full-array hash record is malformed")
    hashes = [(match.group(1), match.group(2)) for match in hash_matches]
    if (len(hashes) != 2 or {name for name, _ in hashes} != {"s114", "s114_ref"}
            or any(value != correctness["expected_output_hash"] for _, value in hashes)):
        raise ValueError("s114 and reference full-array hashes differ from the fixed oracle")
    if scale_pass:
        if (set(rows) != {"s114", "s114_ref"} or not_timed
                or len(candidate_rows) != 2):
            raise ValueError("passing s114 counter gate requires exactly two timing rows")
    elif rows or {(m.group(1), m.group(2)) for m in not_timed} != {
            ("s114", "s114"), ("s114_ref", "s114_ref")} or len(candidate_rows) != 2:
        raise ValueError("failed s114 counter gate must suppress both timing rows")

    checksums_by_selector = {}
    parsed_cycles = {}
    for name, (cycle_text, decimal_text, hex_text) in rows.items():
        target_cycles = int(cycle_text)
        try:
            decimal_value = float(decimal_text)
            hex_value = float.fromhex(hex_text)
        except ValueError as exc:
            raise ValueError("s114 checksum is malformed") from exc
        if (target_cycles <= 0 or not math.isfinite(decimal_value)
                or not math.isfinite(hex_value)
                or not math.isclose(decimal_value, hex_value, rel_tol=1e-7, abs_tol=1e-12)):
            raise ValueError("s114 timing or decimal/hex checksum is invalid")
        checksums_by_selector[name] = decimal_value
        parsed_cycles[name] = target_cycles
    if checksums_by_selector and not math.isclose(
            checksums_by_selector["s114"], checksums_by_selector["s114_ref"],
            rel_tol=1e-7, abs_tol=1e-12):
        raise ValueError("s114 and reference result checksums differ within one role")
    return {"selector": selected, "raw_cycles": parsed_cycles.get("s114"),
            "reference_cycles": parsed_cycles.get("s114_ref"),
            "output_hash": correctness["expected_output_hash"],
            "counter_scale": {"iterations": iterations, "cycles": cycles,
                              "ratio": ratio, "status": "pass" if scale_pass else "fail"},
            "timing_valid": scale_pass, "row_count": len(rows),
            "raw_cycles_primary": True}


def _validate_s31111_stdout(lines: list[str], manifest: dict, selector: str) -> dict:
    """Validate the s31111 post-BENCH_STOP result oracle and timing tuple."""
    correctness = manifest["correctness"]
    if selector not in correctness["selectors"]:
        raise ValueError("s31111 selector is outside the fixed workload contract")
    oracle = ("S31111_ORACLE result_bits=" + correctness["expected_result_bits"]
              + " expected_bits=" + correctness["expected_result_bits"]
              + " input_fnv64=" + correctness["expected_input_fnv1a64"])
    selected_oracle = re.compile(r"\s*" + re.escape(selector) + r"\s*\|\s*"
                                 + re.escape(oracle))
    selected_records = [line for line in lines if selected_oracle.fullmatch(line)]
    bare_records = [line for line in lines if line == oracle]
    all_records = [line for line in lines if "S31111_ORACLE" in line]
    if len(selected_records) != 1 or len(bare_records) != 1 or len(all_records) != 2:
        raise ValueError("s31111 requires exactly two expected oracle records")

    # The oracle prints between the selector label and time_function's normal
    # cycle/checksum tuple, so s31111's numeric timing row is unlabeled.
    row_pattern = re.compile(
        r"\s*([0-9]+)\s*\|\s*([-+0-9.eE]+)\s*\|\s*([-+0-9a-fA-Fx.pP]+)\s*")
    rows = [match for line in lines if (match := row_pattern.fullmatch(line))]
    if len(rows) != 1:
        raise ValueError("s31111 output must contain exactly one timing row")
    cycles = int(rows[0].group(1))
    if cycles <= 0:
        raise ValueError("s31111 target cycle count must be positive")
    try:
        checksum = float(rows[0].group(2))
        hex_checksum = float.fromhex(rows[0].group(3))
    except ValueError as exc:
        raise ValueError("s31111 checksum is malformed") from exc
    if (not math.isfinite(checksum) or not math.isfinite(hex_checksum)
            or not math.isclose(checksum, hex_checksum, rel_tol=1e-7, abs_tol=1e-12)):
        raise ValueError("s31111 decimal and hexadecimal checksums disagree")
    return {"selector": selector, "raw_cycles": cycles,
            "checksum": rows[0].group(2), "hex_checksum": rows[0].group(3),
            "checksum_value": checksum,
            "oracle_result_bits": correctness["expected_result_bits"],
            "input_fnv1a64": correctness["expected_input_fnv1a64"],
            "oracle_record_count": len(all_records), "row_count": 1,
            "raw_cycles_primary": True}


def _ssh_args(site: dict) -> list[str]:
    return ["ssh", "-i", site["ssh_key"], "-o", "BatchMode=yes",
            "-o", "StrictHostKeyChecking=yes", "-o", "UserKnownHostsFile=" + site["known_hosts"],
            "-o", "ConnectTimeout=15", "-o", "ServerAliveInterval=5",
            "-o", "ServerAliveCountMax=2", "ubuntu@" + site["worker_ip"]]


@contextmanager
def generic_guard(directory: Path, task: str):
    """Guard one admitted generic workload task without the SPEC stage verifier."""
    if task not in ("infrasetup", "runworkload"):
        raise ValueError("unsupported generic native manager task")
    out = Path(directory).resolve()
    plan = verify_stage(out)
    site = verify_platform(
        Path(plan["platform_path"]),
        allowed_workload=stage_workload_allowlist(
            plan["identity"]["workload_id"], plan["name"],
            plan.get("prior_generated_workloads", ())))
    image = _strict_json(out / "image-receipt.json")
    preflight = _strict_json(out / "preflight.json")
    if (image.get("image_id") != plan["image_id"]
            or image.get("plan_sha256") != sha256(out / "plan.json")
            or image.get("runtime_sha256") != plan["runtime_sha256"]):
        raise ValueError("generic image receipt is stale or mismatched")
    for field in ("rootfs", "bootbinary"):
        path = Path(image[field])
        if path.is_symlink() or sha256(path) != image[field + "_sha256"]:
            raise ValueError("generic image artifact changed: " + field)
    if image["bootbinary_sha256"] != plan["expected_bootbinary_sha256"]:
        raise ValueError("generic image has the wrong accepted bootbinary")
    if (preflight.get("read_only") is not True
            or preflight.get("reservation_held_after_check") is not False
            or preflight.get("platform_sha256") != plan["identity"]["platform_sha256"]
            or preflight.get("worker", {}).get("idle") is not True
            or preflight.get("worker", {}).get("instance_id") != plan["worker_id"]
            or preflight.get("worker", {}).get("agfi") != AGFI
            or preflight.get("worker", {}).get("driver_sha256") != DRIVER_SHA):
        raise ValueError("fresh generic worker preflight does not match the accepted target")
    checked = preflight.get("checked_at")
    if type(checked) not in (int, float) or not math.isfinite(checked) or not 0 <= time.time() - checked <= 300:
        raise ValueError("fresh generic worker preflight required")
    workdir = Path(site["chipyard_root"]) / "sims/firesim/deploy/workloads"
    installed = _strict_json(workdir / (plan["name"] + ".json"))
    if installed.get("benchmark_name") != plan["name"] or installed.get("workloads"):
        raise ValueError("expected exactly the staged generic workload")
    for key, field in (("common_rootfs", "rootfs"), ("common_bootbinary", "bootbinary")):
        path = (workdir / plan["name"] / installed[key]).resolve()
        if path != Path(image[field]).resolve() or sha256(path) != image[field + "_sha256"]:
            raise ValueError("installed generic workload uses a different " + field)
    if task == "runworkload":
        prior = _strict_json(out / "infrasetup-completion.json")
        if prior.get("returncode") != 0:
            raise ValueError("successful same-stage infrastructure setup is required")
    if (out / (task + ".started.json")).exists():
        raise ValueError("generic native task already attempted; prepare a fresh stage")
    ssh = _ssh_args(site)
    lease = subprocess.Popen(ssh + ["flock -n /home/ubuntu/rocket-runtime.lock -c 'echo SATURN_GENERIC_C_LEASE; cat >/dev/null'"],
                             stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    try:
        if lease.stdout.readline().strip() != "SATURN_GENERIC_C_LEASE":
            raise RuntimeError("worker is reserved by another controller")
        expected = {"sdk": SDK, "instance": site["worker_id"], "agfi": AGFI,
                    "driver": DRIVER_SHA,
                    "required_free_bytes": 1024**3 + (2 * Path(image["rootfs"]).stat().st_size
                                                       if task == "infrasetup" else 0)}
        if task == "runworkload":
            expected["images"] = {plan["name"] + "0-" + Path(image[key]).name:
                                   image[key + "_sha256"] for key in ("rootfs", "bootbinary")}
        subprocess.run(ssh + ["python3 - " + shlex.quote(json.dumps(expected))],
                       input=REMOTE_CHECK, text=True, capture_output=True, check=True, timeout=120)
        started = time.time()
        if started > checked + 300:
            raise ValueError("generic worker preflight expired during image checks")
        record = {"backend": "fpga", "task": task, "image_id": plan["image_id"],
                  "worker_id": plan["worker_id"], "worker_lease_held": True,
                  "agfi": AGFI, "driver_sha256": DRIVER_SHA, "vlen_bits": 256,
                  "workload_id": plan["identity"]["workload_id"],
                  "sample": plan["identity"]["sample"], "started_at": started,
                  "plan_sha256": sha256(out / "plan.json"),
                  "image_receipt_sha256": sha256(out / "image-receipt.json"),
                  "preflight_sha256": sha256(out / "preflight.json")}
        with (out / (task + ".started.json")).open("x") as stream:
            stream.write(json.dumps(record, indent=2) + "\n")
        rc = 0
        try:
            yield
        except BaseException as exc:
            rc = (exc.code or 0) if isinstance(exc, SystemExit) and isinstance(exc.code, (int, type(None))) else 1
            raise
        finally:
            if lease.poll() is not None:
                rc = 1
            record.update(returncode=rc, finished_at=time.time())
            with (out / (task + "-completion.json")).open("x") as stream:
                stream.write(json.dumps(record, indent=2) + "\n")
    finally:
        if lease.stdin:
            lease.stdin.close()
        try:
            lease.wait(timeout=30)
        except subprocess.TimeoutExpired:
            lease.terminate()
            lease.wait(timeout=10)


def _runner(identity: dict) -> str:
    manifest = fixed_manifest(identity["workload_id"])
    variant_items = list(manifest["variants"].items())
    if (identity["workload_id"] in N24_DIRECT_STRIDED_WORKLOADS
            or identity["workload_id"] in COMPREHENSIVE_V2_MIXED_WORKLOADS):
        order_map = manifest["measurement"]["role_order_by_sample"]
        order = order_map.get(str(identity.get("sample")))
        if order is None or set(order) != set(manifest["variants"]) or len(order) != len(set(order)):
            raise ValueError("N=24 sample has no fixed balanced role order")
        variant_items = [(name, manifest["variants"][name]) for name in order]
    if identity["workload_id"] in STRIDED_MEMORY_INTERACTION_WORKLOADS:
        order_map = manifest["measurement"]["role_order_by_sample"]
        order = order_map.get(str(identity.get("sample")))
        if order is None or set(order) != set(manifest["variants"]) \
                or len(order) != len(set(order)):
            raise ValueError("strided interaction sample has no fixed balanced role order")
        variant_items = [(name, manifest["variants"][name]) for name in order]
    if identity["workload_id"] in DIVREM_BALANCED_ROLE_WORKLOADS:
        order_map = manifest["measurement"]["role_order_by_sample"]
        order = order_map.get(str(identity.get("sample")))
        if (order is None or set(order) != set(manifest["variants"])
                or len(order) != len(set(order))):
            raise ValueError("N12 DIV/REM sample has no fixed balanced role order")
        variant_items = [(name, manifest["variants"][name]) for name in order]
    if identity["workload_id"] in INTEGRATED_CAMPAIGN_WORKLOADS:
        order_map = manifest["measurement"]["role_order_by_sample"]
        order = order_map.get(str(identity.get("sample")))
        if (order is None or len(order) != len(manifest["variants"])
                or set(order) != set(manifest["variants"])):
            raise ValueError("campaign sample has no fixed balanced case/role order")
        variant_items = [(name, manifest["variants"][name]) for name in order]
    progress_interval = identity.get("progress_interval_seconds", 0)
    if (type(progress_interval) is not int
            or (progress_interval != 0 and not 1 <= progress_interval <= 600)):
        raise ValueError("diagnostic progress interval must be 0 or 1..600 simulated seconds")
    lines = ["#!/bin/sh", "set -eu", f"ROOT={WORKLOAD_ROOT}", 'RESULT="$ROOT/result"',
             # Emit runner entry before the first guest filesystem operation.
             # Older timeout UARTs stopped at the S99run launch line; placing
             # this marker after mkdir/identity writes could not distinguish
             # a pre-entry delay from a guest setup stall.
             "printf 'SATURN_GENERIC_C_BEGIN|workload=%s|sample=%s|nonce=%s\\n' "
             + " ".join(shlex.quote(str(identity.get(key, "")))
                       for key in ("workload_id", "sample", "nonce")),
             'test ! -e "$RESULT"', 'mkdir -p "$RESULT/variants" "$ROOT/work"',
             "printf '%s\\n' " + shlex.quote(json.dumps(identity, sort_keys=True))
             + ' > "$RESULT/identity.json"',
             'cat /proc/cpuinfo > "$RESULT/cpuinfo.txt"',
             'uname -a > "$RESULT/uname.txt"',
             'sha256sum "$ROOT/rvv-probe" > "$RESULT/probe.sha256"',
             '"$ROOT/rvv-probe" > "$RESULT/probe.txt" 2>&1',
             'IFS=" " read -r probe_sha _ < "$RESULT/probe.sha256"',
             'printf "SATURN_GENERIC_C_PROBE_PASS|sha=%s\\n" "$probe_sha"',
             'failures=0']
    for name, item in variant_items:
        program = WORKLOAD_ROOT + "/bundle/" + item["path"]
        work = WORKLOAD_ROOT + "/work/" + name
        argv = manifest.get("runner_contract", {}).get("commands", {}).get(name, [])
        lines += [
            f"mkdir -p {shlex.quote(work)}",
            f"cp {shlex.quote(program)} {shlex.quote(work + '/program')}",
            f"chmod 500 {shlex.quote(work + '/program')}",
            f"printf '%s  %s\\n' {shlex.quote(item['elf_sha256'])} {shlex.quote(work + '/program')} | sha256sum -c - >/dev/null",
            f"printf 'SATURN_ROLE_BEGIN|{name}|elf={item['elf_sha256']}\\n'",
        ]
        if manifest["workload_id"] == "tsvc-validation-batch-v1":
            lines.append(
                f"printf 'SATURN_TSVC_PROCESS|phase=start|role={item['role']}|"
                f"kernel={item['kernel']}|elf={item['elf_sha256']}\\n'")
        role_env = (f"SATURN_ROLE_NAME={shlex.quote(name)} "
                    if manifest["workload_id"] == "s114-bounded-cycle-v1" else "")
        if manifest["workload_id"] == "tsvc-validation-batch-v1":
            role_env = (f"SATURN_ROLE_NAME={shlex.quote(item['role'])} "
                        "SATURN_PROGRESS_DEVICE=/dev/console ")
        if manifest["workload_id"] == "tsvc2-portable-s000-v1":
            role_env = (f"SATURN_ROLE_NAME={shlex.quote(item['role'])} "
                        "SATURN_PROGRESS_DEVICE=/dev/console ")
        if manifest["workload_id"] in ORIGINAL_PORTABLE_TSVC_WORKLOADS:
            role_env = (f"SATURN_ROLE_NAME={shlex.quote(item['role'])} "
                        "SATURN_PROGRESS_DEVICE=/proc/self/fd/2 ")
        if manifest["workload_id"] in ORIGINAL_PORTABLE_TSVC_REDUCTION_WORKLOADS:
            # This runner's support code writes directly to inherited stderr;
            # it must not need to open a guest device or procfs path.
            role_env = f"SATURN_ROLE_NAME={shlex.quote(item['role'])} "
        if manifest["workload_id"] in ORIGINAL_PORTABLE_TSVC_BATCH_WORKLOADS:
            role_env = (f"SATURN_ROLE_NAME={shlex.quote(item['role'])} "
                        "SATURN_PROGRESS_DEVICE=/proc/self/fd/2 ")
            lines += [
                "progress_stat=$(stat -c '%F|%a|%u|%g' /dev/console 2>/dev/null || printf 'missing')",
                "progress_writable=0; test -w /dev/console && progress_writable=1 || true",
                "progress_probe_err=$RESULT/progress-open.err",
                "if [ -e /dev/console ]; then if (exec 9>>/dev/console) 2>\"$progress_probe_err\"; then progress_open_fd=9; progress_open_errno_text=none; progress_open_error=none; else progress_open_fd=-1; progress_open_errno_text=see-error-text; progress_open_error=$(cat \"$progress_probe_err\"); fi; else progress_open_fd=-1; progress_open_errno_text=ENOENT; progress_open_error=path-absent; fi",
                "if [ -e /proc/self/fd/2 ]; then if (exec 9>>/proc/self/fd/2) 2>\"$progress_probe_err\"; then inherited_open_fd=9; inherited_open_errno_text=none; inherited_open_error=none; else inherited_open_fd=-1; inherited_open_errno_text=see-error-text; inherited_open_error=$(cat \"$progress_probe_err\"); fi; else inherited_open_fd=-1; inherited_open_errno_text=ENOENT; inherited_open_error=path-absent; fi",
                "printf 'SATURN_PROGRESS_PROBE|device=/dev/console|stat=%s|writable=%s|open_fd=%s|open_errno_text=%s|open_error=%s\\n' \"$progress_stat\" \"$progress_writable\" \"$progress_open_fd\" \"$progress_open_errno_text\" \"$progress_open_error\"",
                "printf 'SATURN_PROGRESS_CHANNEL|configured=/proc/self/fd/2|open_fd=%s|open_errno_text=%s|open_error=%s\\n' \"$inherited_open_fd\" \"$inherited_open_errno_text\" \"$inherited_open_error\"",
            ]
        if (manifest["workload_id"] in INTEGRATED_CAMPAIGN_WORKLOADS
                and item["kind"] == "tsvc-original"):
            role_env = (f"SATURN_ROLE_NAME={shlex.quote(name)} "
                        "SATURN_PROGRESS_DEVICE=/proc/self/fd/2 ")
        invocation = (f"(cd {shlex.quote(work)} && {role_env}exec ./program"
                      + (" " + " ".join(shlex.quote(arg) for arg in argv) if argv else "")
                      + f") > {shlex.quote(WORKLOAD_ROOT + '/result/variants/' + name + '.stdout')}")
        live_stderr_workloads = (ORIGINAL_PORTABLE_TSVC_WORKLOADS
                                 | ORIGINAL_PORTABLE_TSVC_REDUCTION_WORKLOADS
                                 | ORIGINAL_PORTABLE_TSVC_BATCH_WORKLOADS
                                 | INTEGRATED_CAMPAIGN_WORKLOADS)
        if manifest["workload_id"] not in live_stderr_workloads:
            invocation += (f" 2> {shlex.quote(WORKLOAD_ROOT + '/result/variants/' + name + '.stderr')}")
        if progress_interval:
            # Diagnostic-only monitor. It runs the exact role ELF, but a
            # second guest process consumes CPU, so these stages cannot be
            # used for performance evaluation. The /proc executable link
            # confirms exec completed; later stat ticks show that this guest
            # process accumulated CPU time. Neither proves entry to main or
            # completion of a benchmark loop. Simulator heartbeat alone is
            # not guest progress.
            lines += [invocation + " &", 'pid=$!', "set +e",
                      'while kill -0 "$pid" 2>/dev/null; do',
                      '  stat_line=$(cat "/proc/$pid/stat" 2>/dev/null || true)',
                      '  set -- $stat_line',
                      '  if [ "$#" -lt 15 ] || [ "$3" = "Z" ]; then break; fi',
                      '  exe_path=$(readlink "/proc/$pid/exe" 2>/dev/null || true)',
                      f'  if [ "$exe_path" = {shlex.quote(work + "/program")} ]; then',
                      f"    printf 'SATURN_ROLE_EXEC_OK|{name}|pid=%s|elf={item['elf_sha256']}\\n' \"$pid\"",
                      '    break',
                      '  fi',
                      '  sleep 1',
                      'done',
                      'while :; do',
                      '  if ! kill -0 "$pid" 2>/dev/null; then break; fi',
                      f"  sleep {progress_interval}",
                      '  stat_line=$(cat "/proc/$pid/stat" 2>/dev/null || true)',
                      '  set -- $stat_line',
                      '  if [ "$#" -lt 15 ] || [ "$3" = "Z" ]; then break; fi',
                      '  shift 13',
                      f"  printf 'SATURN_ROLE_PROGRESS|{name}|pid=%s|utime_ticks=%s|stime_ticks=%s\\n' \"$pid\" \"$1\" \"$2\"",
                      'done',
                      'wait "$pid"', 'status=$?', "set -e"]
        else:
            lines += ["set +e", invocation, "status=$?", "set -e"]
        # Original portable TSVC progress uses inherited stderr as the live
        # FireMarshal UART channel. Do not capture it and relay with `cat` only
        # after process exit: that hides progress during a hang and adds a
        # guest-side process after every benchmark role.
        if manifest["workload_id"] == "tsvc-validation-batch-v1":
            lines.append(
                f"printf 'SATURN_TSVC_PROCESS|phase=complete|role={item['role']}|"
                f"kernel={item['kernel']}|status=%s\\n' \"$status\"")
        lines += [
            f"printf '%s\\n' \"$status\" > {shlex.quote(WORKLOAD_ROOT + '/result/variants/' + name + '.status')}",
            f"sha256sum {shlex.quote(work + '/program')} > {shlex.quote(WORKLOAD_ROOT + '/result/variants/' + name + '.elf.sha256')}",
        ]
        if manifest["workload_id"] in INTEGRATED_CAMPAIGN_WORKLOADS:
            stdout_path = WORKLOAD_ROOT + "/result/variants/" + name + ".stdout"
            lines += [
                f"output_sha=$(sha256sum {shlex.quote(stdout_path)} | cut -d' ' -f1)",
                f"printf 'CAMPAIGN_OUTPUT_BEGIN|role={name}|sha256=%s\\n' \"$output_sha\"",
                # Use shell builtins to relay the small fixed result record.
                # BusyBox cat has intermittently faulted in the FireSim guest
                # after printing the last campaign result, truncating the
                # completion markers and collection receipt even though the
                # benchmark roles themselves returned success.
                f"while IFS= read -r output_line || [ -n \"$output_line\" ]; do printf '%s\\n' \"$output_line\"; done < {shlex.quote(stdout_path)}",
                f"printf 'CAMPAIGN_OUTPUT_END|role={name}|sha256=%s\\n' \"$output_sha\"",
            ]
        if manifest["workload_id"] in {
                "integer-divrem-stock-numerical-integrated-v2-n12-capture-v1",
                "integer-divrem-stock-numerical-integrated-v2-n12-poster-v1",
                "integer-divrem-stock-numerical-integrated-v2-n12-poster-v2"}:
            # Preserve the exact fixed ELF stdout in UART before FireMarshal's
            # result transfer and the runner's final sync. This is post-run
            # output only; it does not change the timed executable or its
            # measurement interval.
            lines.append(f"cat {shlex.quote(WORKLOAD_ROOT + '/result/variants/' + name + '.stdout')}")
            lines.append(f"cat {shlex.quote(WORKLOAD_ROOT + '/result/variants/' + name + '.stderr')}")
        lines += [
            f"printf 'SATURN_ROLE_END|{name}|status=%s\\n' \"$status\"",
            'if [ "$status" -ne 0 ]; then failures=1; fi',
        ]
    lines += ['printf "%s\\n" "$failures" > "$RESULT/job.status"',
              'printf "%s\\n" "$failures" > "$RESULT/collection.status"',
              'printf "SATURN_GENERIC_C_COLLECTION=%s\\n" "$failures"']
    if manifest["workload_id"] not in INTEGRATED_CAMPAIGN_WORKLOADS:
        lines.append("sync")
    # FireMarshal's terminate_on_completion owns shutdown; no guest power/reset
    # command is added to the workload.
    return "\n".join(lines) + "\n"


def _file_hashes(root: Path) -> dict[str, str]:
    return {name: sha256(root / name) for name in sorted(regular_tree(root))}


def stage(bundle: Path, platform_path: Path, output: Path, sample: int = 0,
          progress_interval_seconds: int = 0,
          image_build_mode: str = "marshal-inherited",
          prior_generated_workloads: tuple[str, ...] = ()) -> dict:
    """Write a private FireMarshal stage; this function never builds or dispatches."""
    if type(sample) is not int or sample < 0:
        raise ValueError("sample must be a nonnegative integer")
    if (type(progress_interval_seconds) is not int
            or (progress_interval_seconds != 0
                and not 1 <= progress_interval_seconds <= 600)):
        raise ValueError("diagnostic progress interval must be 0 or 1..600 simulated seconds")
    if image_build_mode not in ("marshal-inherited", "locked-rootfs-overlay-v1"):
        raise ValueError("unsupported generic image construction mode")
    bundle_receipt = verify_bundle(bundle)
    manifest = validate_manifest(_strict_json(Path(bundle) / "manifest.json"))
    if (image_build_mode == "locked-rootfs-overlay-v1"
            and manifest["workload_id"] not in LOCKED_ROOTFS_OVERLAY_WORKLOADS):
        raise ValueError("locked-rootfs image mode is restricted to fixed admitted overlay workloads")
    if (manifest["workload_id"] == "tsvc-validation-batch-v1"
            and progress_interval_seconds != 0):
        raise ValueError("TSVC in-program progress markers replace the perturbing CPU monitor")
    stage_allowlist = stage_workload_allowlist(
        manifest["workload_id"], prior_names=prior_generated_workloads)
    site = verify_platform(platform_path, allowed_workload=stage_allowlist)
    if (site["artifacts"]["driver"]["sha256"] != DRIVER_SHA
            or site["worker_id"] not in {"i-06397d31ea48ce801", "i-004583aa06559da95"}):
        raise ValueError("platform is outside the accepted two-worker Saturn lane")
    firesim_dir = str(Path(site["chipyard_root"]).resolve() / "sims/firesim")
    adapter = Path(site["artifacts"]["native_manager_adapter"]["path"]).read_text()
    adapter = bind_native_manager_firesim_root(adapter, firesim_dir)
    output = Path(output).resolve()
    repo_root = HERE.parents[3]
    if output == repo_root or repo_root in output.parents:
        raise ValueError("generated stage must be outside the source checkout")
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    identity = {
        "schema": "saturn-generic-c-run-v1", "workload_id": manifest["workload_id"],
        "manifest_sha256": bundle_receipt["manifest_sha256"],
        "platform_sha256": sha256(Path(platform_path)), "worker_id": site["worker_id"],
        "agfi": AGFI, "driver_sha256": DRIVER_SHA, "vlen_bits": 256, "dlen_bits": 128,
        "sample": sample, "nonce": uuid.uuid4().hex,
        "progress_interval_seconds": progress_interval_seconds,
        "image_build_mode": image_build_mode,
        "prior_generated_workloads": list(prior_generated_workloads),
    }
    script = _runner(identity)
    image_id = hashlib.sha256((canonical(identity) + hashlib.sha256(script.encode()).hexdigest()).encode()).hexdigest()
    name = "saturn-generic-c-" + image_id[:24]
    # Revalidate against the exact generated descriptor ID for every workload.
    # The first source check admits only previously retained IDs; after the
    # image identity is known, this check permits this one new descriptor and
    # still rejects arbitrary untracked files.
    verify_platform(
        platform_path,
        allowed_workload=stage_workload_allowlist(
            manifest["workload_id"], name, prior_generated_workloads))
    overlay = output / "overlay/root/saturn-generic-c"
    (overlay / "bundle/programs").mkdir(parents=True)
    shutil.copyfile(Path(bundle) / "manifest.json", overlay / "bundle/manifest.json")
    copied_program_paths = set()
    for variant in manifest["variants"].values():
        if variant["path"] in copied_program_paths:
            continue
        copied_program_paths.add(variant["path"])
        destination = overlay / "bundle" / variant["path"]
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(Path(bundle) / variant["path"], destination)
        destination.chmod(0o500)
    probe = overlay / "rvv-probe"
    shutil.copyfile(site["artifacts"]["rvv_probe"]["path"], probe)
    probe.chmod(0o500)
    (overlay / "run.sh").write_text(script)
    (overlay / "run.sh").chmod(0o500)
    (overlay / "stage-identity.json").write_text(json.dumps(identity, sort_keys=True) + "\n")
    workload = {"name": name, "base": "br-base.json", "rootfs-size": "1GiB",
                "workdir": str(output), "overlay": str(output / "overlay"),
                "command": "sh " + RUNNER_PATH,
                "outputs": [WORKLOAD_ROOT + "/result"]}
    (output / "workload.json").write_text(json.dumps(workload, indent=2) + "\n")
    runtime = yaml.safe_load(Path(site["artifacts"]["runtime_template"]["path"]).read_text())
    runtime["run_farm"] = {"base_recipe": "run-farm-recipes/externally_provisioned.yaml",
                           "recipe_arg_overrides": {"run_farm_hosts_to_use": [{site["worker_ip"]: "one_fpga_spec"}]}}
    runtime["metasimulation"]["metasimulation_enabled"] = False
    runtime.setdefault("host_debug", {})["zero_out_dram"] = True
    runtime["target_config"].update(topology="no_net_config", no_net_num_nodes=1,
                                    default_hw_config="firesim_saturn_REFV256D128_rocket_singlecore_no_nic_l2_llc4mb_ddr3",
                                    plusarg_passthrough="")
    if manifest["workload_id"] == "tracerv-transport-smoke-v1":
        trace = manifest["trace_transport"]
        runtime["tracing"] = {
            "enable": True, "selector": str(trace["selector"]),
            "start": trace["linked_symbol_addresses"][trace["start_symbol"]],
            "end": trace["linked_symbol_addresses"][trace["end_symbol"]],
            "output_format": str(trace["output_format"]),
        }
        runtime["target_config"]["plusarg_passthrough"] = trace["plusarg_passthrough"]
    runtime["workload"].update(workload_name=name + ".json", terminate_on_completion=True,
                               suffix_tag=image_id[:16])
    (output / "config_runtime.yaml").write_text(yaml.safe_dump(runtime, sort_keys=False))
    hwdb = {"firesim_saturn_REFV256D128_rocket_singlecore_no_nic_l2_llc4mb_ddr3": {
        "agfi": AGFI,
        "driver_tar": Path(site["artifacts"]["driver_bundle"]["path"]).as_uri(),
        "deploy_quintuplet_override": None,
        "deploy_makefrag_override": str(Path(site["chipyard_root"]) / "generators/firechip/chip/src/main/makefrag/firesim"),
        "custom_runtime_config": None,
    }}
    (output / "config_hwdb.yaml").write_text(yaml.safe_dump(hwdb, sort_keys=False))
    # Reuse the accepted native manager adapter, but bind it to this immutable
    # stage and the accepted known_hosts file exactly as the SPEC staging lane does.
    chia_root = Path(site["chipyard_root"]).resolve().parent / "chia_262"
    runtime_policy = chia_root / "chia/firesim/runtime_policy.py"
    if runtime_policy.is_symlink() or not runtime_policy.is_file():
        raise ValueError("reviewed CHIA FireSim runtime policy is missing")
    runtime_policy_sha256 = sha256(runtime_policy)
    replacements = {
        "'config_runtime_saturn_gate.yaml'": repr(str((output / "config_runtime.yaml").resolve())),
        "'config_hwdb.yaml'": repr(str((output / "config_hwdb.yaml").resolve())),
        "system_known_hosts='/home/ubuntu/.ssh/known_hosts'":
            "system_known_hosts=" + repr(str(Path(site["known_hosts"]).resolve())),
    }
    for old, new in replacements.items():
        if adapter.count(old) != 1:
            raise ValueError("accepted native adapter layout changed")
        adapter = adapter.replace(old, new)
    shadow_root = str(HERE.parents[3])
    wrapped = ("import os, sys\n"
               "if not os.environ.get('FIRESIM_SOURCED'):\n"
               "    raise SystemExit('Source the pinned FireSim sourceme-manager.sh before dispatch')\n"
               "sys.path.insert(0, " + repr(shadow_root) + ")\n"
               "sys.path.insert(0, " + repr(str(chia_root)) + ")\n"
               "from examples.rocket_cost_model.microbench.generic_c_lane_v1.adapter import generic_guard\n"
               "with generic_guard(" + repr(str(output)) + ", sys.argv[1]):\n"
               "    exec(compile(" + repr(adapter) + ", __file__, 'exec'), globals())\n")
    (output / "native-manager-staged.py").write_text(wrapped)
    plan = {
        "schema": "saturn-generic-c-stage-v1", "state": "staged-only-not-constructed",
        "image_id": image_id, "name": name, "identity": identity,
        "image_build_mode": image_build_mode,
        "prior_generated_workloads": list(prior_generated_workloads),
        "execution_mode": ("progress-diagnostic" if progress_interval_seconds
                           else "performance-candidate"),
        "bundle": bundle_receipt, "platform_sha256": identity["platform_sha256"],
        "worker_id": site["worker_id"],
        # Keep the reviewed manager-side FireMarshal guard's common platform
        # key while retaining the explicit generic-lane platform_path name.
        "platform": str(Path(platform_path).resolve()),
        "platform_path": str(Path(platform_path).resolve()),
        "firesim_dir": firesim_dir,
        "expected_bootbinary_sha256": site["artifacts"]["base_bootbinary"]["sha256"],
        "overlay_sha256": _file_hashes(output / "overlay"),
        "workload_sha256": sha256(output / "workload.json"),
        "runtime_sha256": sha256(output / "config_runtime.yaml"),
        "trace_transport": (manifest.get("trace_transport")
                            if manifest["workload_id"] == "tracerv-transport-smoke-v1" else None),
        "hwdb_sha256": sha256(output / "config_hwdb.yaml"),
        "adapter_sha256": sha256(output / "native-manager-staged.py"),
        "chia_runtime_policy_path": str(runtime_policy.resolve()),
        "chia_runtime_policy_sha256": runtime_policy_sha256,
    }
    if image_build_mode == "locked-rootfs-overlay-v1":
        builder = HERE / "locked_rootfs_image.py"
        plan["image_builder_sha256"] = sha256(builder)
        plan["locked_base_rootfs_sha256"] = site["artifacts"]["base_rootfs"]["sha256"]
    (output / "plan.json").write_text(json.dumps(plan, indent=2) + "\n")
    return plan


def verify_stage(directory: Path) -> dict:
    """Offline integrity check for a staged descriptor; no FireMarshal command."""
    directory = Path(directory).resolve()
    plan = _strict_json(directory / "plan.json")
    site = verify_platform(
        Path(plan["platform_path"]),
        allowed_workload=stage_workload_allowlist(
            plan["identity"]["workload_id"], plan["name"],
            plan.get("prior_generated_workloads", ())))
    if plan.get("platform") != plan.get("platform_path"):
        raise ValueError("generic stage platform aliases differ")
    expected_firesim_dir = str(Path(site["chipyard_root"]).resolve() / "sims/firesim")
    if plan.get("firesim_dir") != expected_firesim_dir:
        raise ValueError("staged manager FireSim root differs from the pinned source root")
    if plan.get("state") != "staged-only-not-constructed":
        raise ValueError("generic lane stage must not claim image construction")
    mode = plan.get("image_build_mode", "marshal-inherited")
    if (mode not in ("marshal-inherited", "locked-rootfs-overlay-v1")
            or plan["identity"].get("image_build_mode", "marshal-inherited") != mode):
        raise ValueError("generic image build mode is missing or inconsistent")
    if mode == "locked-rootfs-overlay-v1":
        builder = HERE / "locked_rootfs_image.py"
        if (plan["identity"]["workload_id"] not in LOCKED_ROOTFS_OVERLAY_WORKLOADS
                or plan.get("image_builder_sha256") != sha256(builder)
                or plan.get("locked_base_rootfs_sha256")
                != site["artifacts"]["base_rootfs"]["sha256"]):
            raise ValueError("locked-rootfs image builder or accepted base identity changed")
    interval = plan["identity"].get("progress_interval_seconds", 0)
    if (type(interval) is not int
            or (interval != 0 and not 1 <= interval <= 600)):
        raise ValueError("staged diagnostic progress interval is invalid")
    expected_mode = "progress-diagnostic" if interval else "performance-candidate"
    if plan.get("execution_mode") != expected_mode:
        raise ValueError("staged execution mode disagrees with diagnostic monitor")
    if (_file_hashes(directory / "overlay") != plan["overlay_sha256"]
            or sha256(directory / "workload.json") != plan["workload_sha256"]
            or sha256(directory / "config_runtime.yaml") != plan["runtime_sha256"]
            or sha256(directory / "config_hwdb.yaml") != plan["hwdb_sha256"]
            or sha256(directory / "native-manager-staged.py") != plan["adapter_sha256"]):
        raise ValueError("staged generic workload changed after preparation")
    runtime_policy = Path(plan["chia_runtime_policy_path"])
    if (runtime_policy.is_symlink() or not runtime_policy.is_file()
            or sha256(runtime_policy) != plan["chia_runtime_policy_sha256"]):
        raise ValueError("reviewed CHIA FireSim runtime policy changed after preparation")
    if plan["identity"]["platform_sha256"] != sha256(Path(plan["platform_path"])):
        raise ValueError("platform lock changed after staging")
    if site["worker_id"] != plan["worker_id"] or site["artifacts"]["base_bootbinary"]["sha256"] != plan["expected_bootbinary_sha256"]:
        raise ValueError("platform identity changed after staging")
    bundle_receipt = verify_bundle(directory / "overlay/root/saturn-generic-c/bundle")
    if bundle_receipt != plan["bundle"]:
        raise ValueError("bundle identity changed after staging")
    runtime = yaml.safe_load((directory / "config_runtime.yaml").read_text())
    if plan["identity"]["workload_id"] == "tracerv-transport-smoke-v1":
        trace = fixed_manifest("tracerv-transport-smoke-v1")["trace_transport"]
        expected_tracing = {
            "enable": True, "selector": str(trace["selector"]),
            "start": trace["linked_symbol_addresses"][trace["start_symbol"]],
            "end": trace["linked_symbol_addresses"][trace["end_symbol"]],
            "output_format": str(trace["output_format"]),
        }
        if (runtime.get("tracing") != expected_tracing
                or runtime.get("target_config", {}).get("plusarg_passthrough")
                != trace["plusarg_passthrough"]
                or plan.get("trace_transport") != trace):
            raise ValueError("trace stage runtime differs from the fixed trace contract")
    else:
        tracing = runtime.get("tracing", {})
        plusargs = runtime.get("target_config", {}).get("plusarg_passthrough", "")
        if tracing.get("enable") is True or "+trace-test-output" in plusargs:
            raise ValueError("TracerV test output is enabled outside the fixed trace workload")
    return plan


def verify_image(directory: Path, rootfs: Path, bootbinary: Path) -> dict:
    """Bind a built FireMarshal rootfs to the staged overlay and accepted boot image."""
    directory = Path(directory).resolve()
    plan = verify_stage(directory)
    rootfs, bootbinary = Path(rootfs), Path(bootbinary)
    if (rootfs.is_symlink() or bootbinary.is_symlink() or not rootfs.is_file()
            or not bootbinary.is_file()):
        raise ValueError("generic image artifacts must be regular files")
    boot_sha = sha256(bootbinary)
    if boot_sha != plan["expected_bootbinary_sha256"]:
        raise ValueError("generic image uses a different accepted bootbinary")
    with tempfile.TemporaryDirectory() as temp:
        for index, (name, expected) in enumerate(plan["overlay_sha256"].items()):
            components = Path(name).parts
            if Path(name).is_absolute() or any(part in ("", ".", "..") for part in components):
                raise ValueError("unsafe path in staged overlay receipt")
            # debugfs -p preserves file modes. Reusing one temporary name can
            # make later dumps unwritable after a 0500 ELF has been extracted.
            dump = Path(temp) / ("dump-" + str(index))
            subprocess.run(["debugfs", "-R", "dump -p /" + name + " " + str(dump), str(rootfs)],
                           check=True, capture_output=True, timeout=120)
            if not dump.is_file() or sha256(dump) != expected:
                raise ValueError("built image is missing or differs at overlay path " + name)
    return {"schema_version": 1, "image_id": plan["image_id"],
            "plan_sha256": sha256(directory / "plan.json"),
            "rootfs": str(rootfs.resolve()), "rootfs_sha256": sha256(rootfs),
            "bootbinary": str(bootbinary.resolve()), "bootbinary_sha256": boot_sha,
            "runtime_sha256": plan["runtime_sha256"],
            "overlay_sha256": plan["overlay_sha256"]}


def validate_image_receipt_construction(image: dict, verified: dict, plan: dict,
                                        directory: Path, site: dict) -> None:
    """Validate the optional, stage-bound provenance added by the leaf builder.

    ``verify_image`` returns the artifact identity, while the locked-rootfs
    builder adds a construction receipt. Comparing those dictionaries for
    equality incorrectly rejected every successfully built locked-rootfs
    image. Keep the artifact fields exact, and validate the added provenance
    independently instead of discarding it.
    """
    if not isinstance(image, dict) or not isinstance(verified, dict):
        raise ValueError("generic image receipt is malformed")
    if any(image.get(key) != value for key, value in verified.items()):
        raise ValueError("generic image receipt differs from verified image artifacts")

    mode = plan.get("image_build_mode", "marshal-inherited")
    if mode != "locked-rootfs-overlay-v1":
        if set(image) != set(verified):
            raise ValueError("unexpected fields in generic image receipt")
        return

    if set(image) != {*verified, "construction"}:
        raise ValueError("locked-rootfs image receipt has unexpected fields")
    construction = image.get("construction")
    required_construction = {
        "mode", "firemarshal_root", "firemarshal_head", "builder_sha256",
        "base_rootfs_sha256_before", "base_rootfs_sha256_after", "action_graph",
    }
    if not isinstance(construction, dict) or set(construction) != required_construction:
        raise ValueError("locked-rootfs construction receipt is malformed")
    base = site["artifacts"]["base_rootfs"]
    accepted_base = Path(base["path"]).resolve()
    expected_firemarshal_root = accepted_base.parents[3]
    expected_firemarshal_head = subprocess.check_output(
        ["git", "-C", str(site["chipyard_root"]), "rev-parse",
         "HEAD:software/firemarshal"], text=True).strip()
    if (construction.get("mode") != mode
            or construction.get("firemarshal_root") != str(expected_firemarshal_root)
            or construction.get("firemarshal_head") != expected_firemarshal_head
            or construction.get("builder_sha256") != plan.get("image_builder_sha256")
            or construction.get("base_rootfs_sha256_before") != plan.get("locked_base_rootfs_sha256")
            or construction.get("base_rootfs_sha256_after") != plan.get("locked_base_rootfs_sha256")):
        raise ValueError("locked-rootfs construction receipt differs from the staged platform")

    graph = construction.get("action_graph")
    required_graph = {
        "requested_target", "target_file_dependencies", "target_task_dependencies",
        "overlay_calc_dependencies", "overlay_path", "overlay_file_list_is_absent",
        "unreferenced_task_names", "accepted_base_is_input_only",
        "accepted_base_is_build_target",
    }
    expected_overlay = str(Path(directory).resolve() / "overlay")
    expected_deps = sorted((str(accepted_base),
                            str(Path(directory).resolve() / "workload.json")))
    if (not isinstance(graph, dict) or set(graph) != required_graph
            or graph.get("requested_target") != image.get("rootfs")
            or graph.get("target_file_dependencies") != expected_deps
            or graph.get("target_task_dependencies") != []
            or graph.get("overlay_calc_dependencies") != [
                "calc_" + plan["name"] + "_dep"]
            or graph.get("overlay_path") != expected_overlay
            or graph.get("overlay_file_list_is_absent") is not True
            or graph.get("accepted_base_is_input_only") is not True
            or graph.get("accepted_base_is_build_target") is not False):
        raise ValueError("locked-rootfs action graph differs from the reviewed leaf-image path")


def bind_installed_descriptor_artifacts(descriptor_path: Path, resolution_base: Path,
                                        image: dict, receipt_path: Path,
                                        plan_sha256: str,
                                        image_receipt_sha256: str) -> dict:
    """Bind the generated FireMarshal descriptor to exact, verified image files.

    FireMarshal resolves common_rootfs/common_bootbinary relative to the
    workload directory. Generate those strings from the actual manager paths
    instead of guessing a fixed number of parent traversals. Only those two
    fields are changed; the receipt captures both the prior and resulting
    descriptor hashes and the target artifact identities.
    """
    descriptor_path = Path(descriptor_path)
    resolution_base = Path(resolution_base).resolve()
    receipt_path = Path(receipt_path)
    if descriptor_path.is_symlink() or not descriptor_path.is_file():
        raise ValueError("installed workload descriptor must be a regular file")
    if receipt_path.exists() or receipt_path.is_symlink():
        raise ValueError("descriptor artifact-path receipt already exists")
    if not all(re.fullmatch(r"[0-9a-f]{64}", value)
               for value in (plan_sha256, image_receipt_sha256)):
        raise ValueError("malformed stage or image receipt hash")
    if image.get("schema_version") != 1:
        raise ValueError("unsupported generic image receipt")

    installed = _strict_json(descriptor_path)
    if (not isinstance(installed, dict)
            or installed.get("benchmark_name") != descriptor_path.stem
            or installed.get("workloads") not in ([], None)):
        raise ValueError("unexpected installed generic workload descriptor")
    before_sha256 = sha256(descriptor_path)
    artifact_records = {}
    for key, field in (("common_rootfs", "rootfs"),
                       ("common_bootbinary", "bootbinary")):
        raw_target = Path(image[field])
        if raw_target.is_symlink() or not raw_target.is_file():
            raise ValueError("image receipt artifact is not a regular file: " + field)
        target = raw_target.resolve()
        if (not target.is_file()
                or sha256(target) != image[field + "_sha256"]):
            raise ValueError("image receipt artifact changed: " + field)
        relative = os.path.relpath(target, start=resolution_base)
        resolved = (resolution_base / relative).resolve()
        if resolved != target:
            raise ValueError("generated descriptor path does not resolve to image " + field)
        installed[key] = relative
        artifact_records[field] = {
            "descriptor_field": key, "relative_path": relative,
            "resolved_path": str(target), "sha256": image[field + "_sha256"],
        }

    # Avoid overwriting a descriptor changed since it was read. Replace only
    # the exact manager-generated file and preserve its existing permissions.
    mode = stat.S_IMODE(descriptor_path.stat().st_mode)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=descriptor_path.parent,
                                     prefix="." + descriptor_path.name + ".", delete=False) as stream:
        temp_path = Path(stream.name)
        stream.write(json.dumps(installed, indent=2) + "\n")
        stream.flush()
        os.fsync(stream.fileno())
    try:
        os.chmod(temp_path, mode)
        if sha256(descriptor_path) != before_sha256:
            raise ValueError("installed descriptor changed concurrently")
        os.replace(temp_path, descriptor_path)
    finally:
        if temp_path.exists():
            temp_path.unlink()

    after_sha256 = sha256(descriptor_path)
    receipt = {
        "schema": "saturn-generic-c-descriptor-artifacts-v1",
        "image_id": image["image_id"], "plan_sha256": plan_sha256,
        "image_receipt_sha256": image_receipt_sha256,
        "descriptor_path": str(descriptor_path.resolve()),
        "descriptor_before_sha256": before_sha256,
        "descriptor_after_sha256": after_sha256,
        "resolution_base": str(resolution_base), "artifacts": artifact_records,
    }
    with receipt_path.open("x", encoding="utf-8") as stream:
        json.dump(receipt, stream, indent=2)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())
    return receipt


def bind_installed_generic_descriptor(directory: Path) -> dict:
    """Bind the manager-installed descriptor to this verified stage image."""
    directory = Path(directory).resolve()
    plan = verify_stage(directory)
    image_path = directory / "image-receipt.json"
    image = _strict_json(image_path)
    verified = verify_image(directory, Path(image["rootfs"]), Path(image["bootbinary"]))
    site = verify_platform(
        Path(plan["platform_path"]),
        allowed_workload=stage_workload_allowlist(
            plan["identity"]["workload_id"], plan["name"],
            plan.get("prior_generated_workloads", ())))
    validate_image_receipt_construction(image, verified, plan, directory, site)
    workload_dir = (Path(site["chipyard_root"]).resolve()
                    / "sims/firesim/deploy/workloads")
    descriptor_path = workload_dir / (plan["name"] + ".json")
    resolution_base = workload_dir / plan["name"]
    return bind_installed_descriptor_artifacts(
        descriptor_path, resolution_base, image,
        directory / "descriptor-artifact-paths.json",
        sha256(directory / "plan.json"), sha256(image_path))


def validate_integer_divrem_v2_groups(manifest: dict,
                                     results: dict[str, dict]) -> dict[str, dict]:
    """Keep valid trip-count subgroups when one independent role fails its
    counter sanity gate; never admit failed-role timing rows.
    """
    if set(results) != set(manifest["variants"]):
        raise ValueError("DIV/REM v2 role count differs from fixed contract")
    by_n: dict[int, list[str]] = {}
    for name, variant in manifest["variants"].items():
        by_n.setdefault(variant["trip_count"], []).append(name)

    expected_roles = {"rocket-scalar", "saturn-scalar", "parent",
                      "element3", "element4"}
    groups = {}
    for n, names in by_n.items():
        role_names = {name.removeprefix(f"n{n}-") for name in names}
        if role_names != expected_roles or len(names) != len(expected_roles):
            raise ValueError("DIV/REM v2 trip-count role set differs from contract")
        records = [results[name] for name in names]
        if (not all(record["post_oracle"] for record in records)
                or len({record["correctness_line"] for record in records}) != 1):
            raise ValueError("DIV/REM v2 roles did not pass the same correctness oracle")

        valid_names = [name for name in names if results[name]["timing_valid"]]
        failed_names = [name for name in names if not results[name]["timing_valid"]]
        for name in failed_names:
            record = results[name]
            if (record["rows"] or record["row_count"] != 0
                    or record["counter_scale"]["status"] != "fail"):
                raise ValueError("failed DIV/REM v2 role retained timing data")

        row_ids = [[(row["mode"], row["kernel"], row["sample"],
                     row["order"], row["calls"])
                    for row in results[name]["rows"]]
                   for name in valid_names]
        if row_ids and any(ids != row_ids[0] for ids in row_ids[1:]):
            raise ValueError("valid DIV/REM v2 roles have unmatched timing rows")
        valid_records = [results[name] for name in valid_names]
        if (valid_records
                and len({canonical(record["mode_checksums"])
                         for record in valid_records}) != 1):
            raise ValueError("valid DIV/REM v2 role correctness differs")

        groups[str(n)] = {
            "status": ("complete" if not failed_names else
                       "partial" if valid_names else "counter-gate-failed"),
            "comparison_usable": len(valid_names) >= 2,
            "roles_with_valid_timing": valid_names,
            "roles_without_timing": failed_names,
            "matched_row_count_per_valid_role": (
                len(row_ids[0]) if row_ids else 0),
            "all_valid_timing_roles_matched": bool(row_ids),
        }
    return groups


def validate_guest_progress_markers(uart: str, identity: dict, manifest: dict) -> dict:
    """Bind guest-side process markers to the staged run, not simulator heartbeat."""
    markers = [line.strip() for line in uart.splitlines()
               if "SATURN_GENERIC_C_" in line or "SATURN_ROLE_" in line
               or "SATURN_TSVC_PROCESS|" in line
               or "SATURN_TSVC_PROGRESS|" in line
               or "TSVC_PORTABLE_PROGRESS|" in line
               or "TSVC_ORIGINAL_PROGRESS|" in line
               or "SATURN_S114_GUEST_PROGRESS|" in line
               or "SATURN_S114_ISOLATE|" in line
               or "SATURN_S114_TAIL|" in line]
    expected_begin = (
        f"SATURN_GENERIC_C_BEGIN|workload={identity['workload_id']}"
        f"|sample={identity['sample']}|nonce={identity['nonce']}"
    )
    probe_sha = None
    if (not markers or markers[0] != expected_begin or len(markers) < 2
            or not markers[1].startswith("SATURN_GENERIC_C_PROBE_PASS|sha=")):
        raise ValueError("UART is missing the exact guest runner entry marker")
    probe_match = re.fullmatch(r"SATURN_GENERIC_C_PROBE_PASS\|sha=([0-9a-f]{64})",
                               markers[1])
    if not probe_match:
        raise ValueError("UART RVV probe progress marker is malformed")
    probe_sha = probe_match.group(1)
    index = 2
    roles = {}
    exec_re = re.compile(
        r"SATURN_ROLE_EXEC_OK\|([A-Za-z0-9_-]+)\|pid=([1-9][0-9]*)"
        r"\|elf=([0-9a-f]{64})"
    )
    progress_re = re.compile(
        r"SATURN_ROLE_PROGRESS\|([A-Za-z0-9_-]+)\|pid=([1-9][0-9]*)"
        r"\|utime_ticks=([0-9]+)\|stime_ticks=([0-9]+)"
    )
    diagnostic_monitor = bool(identity.get("progress_interval_seconds", 0))
    variant_items = list(manifest["variants"].items())
    order_map = manifest.get("measurement", {}).get("role_order_by_sample", {})
    sample_order = order_map.get(str(identity["sample"])) if isinstance(order_map, dict) else None
    if identity["workload_id"] in N24_DIRECT_STRIDED_WORKLOADS or sample_order is not None:
        order = sample_order
        if (not isinstance(order, list) or len(order) != len(manifest["variants"])
                or set(order) != set(manifest["variants"])):
            raise ValueError("sample has no fixed balanced role order")
        variant_items = [(name, manifest["variants"][name]) for name in order]
    for name, variant in variant_items:
        expected_role = f"SATURN_ROLE_BEGIN|{name}|elf={variant['elf_sha256']}"
        if index >= len(markers) or markers[index] != expected_role:
            raise ValueError("UART role-entry marker/order differs from staged manifest")
        index += 1
        exec_confirmed = False
        if index < len(markers) and markers[index].startswith("SATURN_ROLE_EXEC_OK|"):
            if not diagnostic_monitor:
                raise ValueError("exec marker appears in a performance-candidate UART")
            match = exec_re.fullmatch(markers[index])
            if (not match or match.group(1) != name
                    or match.group(3) != variant["elf_sha256"]):
                raise ValueError("malformed or misattributed guest exec marker")
            exec_confirmed = True
            index += 1
        benchmark_progress = []
        if manifest["workload_id"] == "tsvc-validation-batch-v1":
            kernel = variant["kernel"]
            role = variant["role"]
            expected_start = (f"SATURN_TSVC_PROCESS|phase=start|role={role}|"
                              f"kernel={kernel}|elf={variant['elf_sha256']}")
            if index >= len(markers) or markers[index] != expected_start:
                raise ValueError("TSVC process start marker is missing or misattributed")
            index += 1
            if index >= len(markers) or markers[index] != (
                    f"SATURN_TSVC_PROGRESS|role={role}|phase=main-entry"):
                raise ValueError("TSVC main-entry marker is missing")
            benchmark_progress.append({"phase": "main-entry", "status": "entered"})
            index += 1
            if index >= len(markers) or markers[index] != (
                    f"SATURN_TSVC_PROGRESS|role={role}|phase=init-complete"):
                raise ValueError("TSVC initialization-complete marker is missing")
            benchmark_progress.append({"phase": "init-complete", "status": "complete"})
            index += 1
            for selector in (kernel, kernel + "_ref"):
                for phase in ("kernel-start", "kernel-complete"):
                    expected = (f"SATURN_TSVC_PROGRESS|role={role}|phase={phase}"
                                f"|kernel={selector}")
                    if index >= len(markers) or markers[index] != expected:
                        raise ValueError(f"TSVC {phase} marker is missing or out of order")
                    benchmark_progress.append({"phase": phase, "kernel": selector})
                    index += 1
            if index >= len(markers) or markers[index] != (
                    f"SATURN_TSVC_PROGRESS|role={role}|phase=main-complete"):
                raise ValueError("TSVC main-complete marker is missing")
            benchmark_progress.append({"phase": "main-complete", "status": "complete"})
            index += 1
        if manifest["workload_id"] == "tsvc2-portable-s000-v1":
            phases = ("main-entry", "init-complete", "kernel-start",
                      "kernel-complete", "oracle-pass", "main-complete")
            for phase in phases:
                expected = (f"TSVC_PORTABLE_PROGRESS|role={variant['role']}|"
                            f"kernel=s000|phase={phase}")
                if index >= len(markers) or markers[index] != expected:
                    raise ValueError("portable TSVC progress sequence differs from contract")
                benchmark_progress.append({"phase": phase,
                                           "status": "entered" if phase == "main-entry" else "complete"})
                index += 1
        if manifest["workload_id"] in ORIGINAL_PORTABLE_TSVC_BATCH_WORKLOADS:
            kernel = variant["kernel"]
            phases = ("main-entry", "init-complete", "kernel-start",
                      "kernel-complete", "oracle-pass", "main-complete")
            for phase in phases:
                expected = (f"TSVC_ORIGINAL_PROGRESS|role={variant['role']}|"
                            f"kernel={kernel}|phase={phase}")
                if index >= len(markers) or markers[index] != expected:
                    raise ValueError("portable TSVC batch progress differs from contract")
                benchmark_progress.append({"phase": phase, "kernel": kernel,
                                           "status": "entered" if phase == "main-entry"
                                           else "complete"})
                index += 1
        if (manifest["workload_id"] in INTEGRATED_CAMPAIGN_WORKLOADS
                and variant.get("kind") == "tsvc-original"):
            kernel = variant["kernel"]
            # The runner passes the manifest variant key through
            # SATURN_ROLE_NAME, so campaign progress is bound to the exact
            # executable role (e.g. stock_tsvc_s112_original), not the broad
            # comparison category (stock/integrated).
            role = name
            phases = ("main-entry", "init-complete", "kernel-start",
                      "kernel-complete", "oracle-pass", "main-complete")
            for phase in phases:
                expected = (f"TSVC_ORIGINAL_PROGRESS|role={role}|"
                            f"kernel={kernel}|phase={phase}")
                if index >= len(markers) or markers[index] != expected:
                    raise ValueError("campaign TSVC progress differs from its fixed role contract")
                benchmark_progress.append({"phase": phase, "kernel": kernel,
                                           "status": "entered" if phase == "main-entry"
                                           else "complete"})
                index += 1
        if manifest["workload_id"] in ORIGINAL_PORTABLE_TSVC_WORKLOADS:
            if manifest["workload_id"] in S2102_SCALE_WORKLOADS:
                expected_phases = ["main-entry"]
                for count in manifest["dimensions"]["sweep_counts"]:
                    expected_phases.extend((f"scale-{count}-init-complete",
                                            f"scale-{count}-kernel-start",
                                            f"scale-{count}-kernel-complete",
                                            f"scale-{count}-oracle-pass"))
                expected_phases.append("main-complete")
                for phase in expected_phases:
                    expected = (f"TSVC_ORIGINAL_PROGRESS|role={variant['role']}|"
                                f"kernel=s2102|phase={phase}")
                    if index >= len(markers) or markers[index] != expected:
                        raise ValueError("s2102 scale progress is missing or out of order")
                    benchmark_progress.append({"phase": phase,
                                               "status": "entered" if phase == "main-entry"
                                               else "complete"})
                    index += 1
            else:
                kernel = manifest["dimensions"]["kernel"]
                phases = ("main-entry", "init-complete", "kernel-start",
                          "kernel-complete", "oracle-pass", "main-complete")
                for phase in phases:
                    expected = (f"TSVC_ORIGINAL_PROGRESS|role={variant['role']}|"
                                f"kernel={kernel}|phase={phase}")
                    if index >= len(markers) or markers[index] != expected:
                        raise ValueError("original TSVC progress sequence differs from fixed contract")
                    benchmark_progress.append({"phase": phase,
                                               "status": "entered" if phase == "main-entry" else "complete"})
                    index += 1
        if manifest["workload_id"] in ORIGINAL_PORTABLE_TSVC_REDUCTION_WORKLOADS:
            kernel = manifest["dimensions"]["kernel"]
            phases = ("main-entry", "init-complete", "kernel-start",
                      "kernel-complete", "oracle-pass", "main-complete")
            for phase in phases:
                expected = (f"TSVC_ORIGINAL_PROGRESS|role={variant['role']}|"
                            f"kernel={kernel}|phase={phase}")
                if index >= len(markers) or markers[index] != expected:
                    raise ValueError("original TSVC reduction progress sequence differs from contract")
                benchmark_progress.append({"phase": phase,
                                           "status": "entered" if phase == "main-entry" else "complete"})
                index += 1
        if manifest["workload_id"] == "s114-sequence-isolation-v1":
            expected_cases = manifest["correctness"]["case_names"]
            if index >= len(markers) or markers[index] != (
                    "SATURN_S114_ISOLATE|phase=main-entry"):
                raise ValueError("s114 isolation guest main-entry marker is missing")
            benchmark_progress.append({"case": "main-entry", "status": "entered"})
            index += 1
            for case_name in expected_cases:
                if index >= len(markers) or markers[index] != (
                        f"SATURN_S114_ISOLATE|case={case_name}|status=start"):
                    raise ValueError("s114 isolation guest case-start markers are missing or unordered")
                benchmark_progress.append({"case": case_name, "status": "start"})
                index += 1
                if index >= len(markers) or not re.fullmatch(
                        rf"SATURN_S114_ISOLATE\|case={re.escape(case_name)}\|status=(pass|fail)",
                        markers[index]):
                    raise ValueError("s114 isolation guest case-result marker is missing or incorrect")
                status = markers[index].rsplit("=", 1)[-1]
                benchmark_progress.append({"case": case_name, "status": status})
                index += 1
            failures = sum(event["status"] == "fail" for event in benchmark_progress)
            if index >= len(markers) or markers[index] != (
                    f"SATURN_S114_ISOLATE|result=complete|failed_cases={failures}"):
                raise ValueError("s114 isolation guest completion marker/count is missing or incorrect")
            benchmark_progress.append({"case": "all", "status": "complete",
                                       "failed_cases": failures})
            index += 1
        if manifest["workload_id"] in S114_TAIL_SWEEP_WORKLOADS:
            counts = manifest["correctness"]["outer_counts"]
            if index >= len(markers) or markers[index] != (
                    "SATURN_S114_TAIL|phase=main-entry"):
                raise ValueError("s114 tail sweep guest main-entry marker is missing")
            benchmark_progress.append({"phase": "main-entry", "status": "entered"})
            index += 1
            for count in counts:
                if index >= len(markers) or markers[index] != (
                        f"SATURN_S114_TAIL|outer={count}|start"):
                    raise ValueError("s114 tail sweep guest case-start markers are missing or unordered")
                benchmark_progress.append({"outer": count, "status": "start"})
                index += 1
                if index >= len(markers) or not re.fullmatch(
                        rf"SATURN_S114_TAIL\|outer={count}\|status=(pass|fail)",
                        markers[index]):
                    raise ValueError("s114 tail sweep guest case-result marker is missing or incorrect")
                status = markers[index].rsplit("=", 1)[-1]
                benchmark_progress.append({"outer": count, "status": status})
                index += 1
            failures = sum(event["status"] == "fail" for event in benchmark_progress)
            if index >= len(markers) or markers[index] != (
                    f"SATURN_S114_TAIL|result=complete|failed={failures}"):
                raise ValueError("s114 tail sweep guest completion marker/count is missing or incorrect")
            benchmark_progress.append({"phase": "complete", "failed_cases": failures})
            index += 1
        if manifest["workload_id"] == "s114-bounded-cycle-v1":
            progress_pattern = re.compile(
                r"SATURN_S114_GUEST_PROGRESS\|role=([A-Za-z0-9_-]+)"
                r"\|phase=([a-z-]+)\|n=([0-9]+)\|trial=([0-9]+)"
                r"\|checksum=([0-9a-f]{16})")

            def take_progress(phase, n, trial):
                nonlocal index
                if index >= len(markers):
                    raise ValueError("s114 guest progress marker is missing")
                match = progress_pattern.fullmatch(markers[index])
                if (not match or match.group(1) != name
                        or (match.group(2), int(match.group(3)), int(match.group(4)))
                        != (phase, n, trial)):
                    raise ValueError("s114 guest progress markers are malformed or out of order")
                benchmark_progress.append({"phase": phase, "n": n, "trial": trial,
                                           "checksum": match.group(5)})
                index += 1

            take_progress("main-entry", 0, 0)
            gate_phase = None
            if index < len(markers) and markers[index].startswith(
                    "SATURN_S114_GUEST_PROGRESS|"):
                gate_match = progress_pattern.fullmatch(markers[index])
                if (gate_match and gate_match.group(1) == name
                        and gate_match.group(2) in {"counter-gate-pass", "counter-gate-fail"}
                        and gate_match.group(3) == "0" and gate_match.group(4) == "0"
                        and gate_match.group(5) == "0000000000000000"):
                    gate_phase = gate_match.group(2)
                    benchmark_progress.append({"phase": gate_phase, "n": 0, "trial": 0,
                                               "checksum": gate_match.group(5)})
                    index += 1
            if gate_phase is None:
                raise ValueError("s114 guest counter-gate progress marker is missing")
            for n in manifest["measurement"]["outer_limits"]:
                for trial in range(manifest["measurement"]["trials"]):
                    take_progress("kernel-start", n, trial)
                    take_progress("kernel-complete", n, trial)
        pulses = []
        while index < len(markers) and markers[index].startswith("SATURN_ROLE_PROGRESS|"):
            match = progress_re.fullmatch(markers[index])
            if not match or match.group(1) != name:
                raise ValueError("malformed or misattributed guest CPU-progress marker")
            ticks = (int(match.group(3)), int(match.group(4)))
            if pulses and (ticks[0] < pulses[-1][0] or ticks[1] < pulses[-1][1]):
                raise ValueError("guest CPU-progress ticks moved backwards")
            pulses.append(ticks)
            index += 1
        if pulses and not diagnostic_monitor:
            raise ValueError("CPU-progress markers appear in a performance-candidate UART")
        if manifest["workload_id"] == "tsvc-validation-batch-v1":
            kernel = variant["kernel"]
            role = variant["role"]
            expected_complete = (f"SATURN_TSVC_PROCESS|phase=complete|role={role}|"
                                 f"kernel={kernel}|status=0")
            if index >= len(markers) or markers[index] != expected_complete:
                raise ValueError("TSVC process completion marker is missing or unsuccessful")
            index += 1
        expected_end = f"SATURN_ROLE_END|{name}|status=0"
        if index >= len(markers) or markers[index] != expected_end:
            raise ValueError("UART role-completion marker/order differs from staged manifest")
        index += 1
        tick_delta = ([pulses[-1][0] - pulses[0][0],
                       pulses[-1][1] - pulses[0][1]] if len(pulses) > 1 else [0, 0])
        roles[name] = {
            "status": "completed", "exec_confirmed": exec_confirmed,
            "cpu_progress_samples": len(pulses),
            "cpu_ticks": [list(ticks) for ticks in pulses],
            "cpu_ticks_increased_between_samples": any(tick_delta),
            "cpu_ticks_observed": any(any(ticks) for ticks in pulses),
            "benchmark_progress": benchmark_progress,
        }
    if index != len(markers) - 1 or markers[index] != "SATURN_GENERIC_C_COLLECTION=0":
        raise ValueError("UART collection marker is missing, duplicated, or out of order")
    return {"runner_entered": True, "roles": roles,
            "probe_sha256": probe_sha,
            "diagnostic_cpu_monitor": bool(identity.get("progress_interval_seconds", 0))}


def validate_guest_result(directory: Path, identity: dict) -> dict:
    """Validate every admitted role binary, stdout protocol and process status."""
    directory = Path(directory)
    manifest = validate_manifest(fixed_manifest(identity["workload_id"]))
    if _strict_json(directory / "identity.json") != identity:
        raise ValueError("guest identity differs from staged run")
    if (directory / "job.status").read_text().strip() != "0":
        raise ValueError("guest workload did not exit cleanly")
    if (directory / "collection.status").read_text().strip() != "0":
        raise ValueError("guest collection reports a failed variant")
    results = {}
    for name, variant in manifest["variants"].items():
        result_root = directory / "variants"
        if (result_root / (name + ".status")).read_text().strip() != "0":
            raise ValueError("variant failed: " + name)
        digest_fields = (result_root / (name + ".elf.sha256")).read_text().split()
        if not digest_fields or digest_fields[0] != variant["elf_sha256"]:
            raise ValueError("guest executed the wrong ELF: " + name)
        stdout = (result_root / (name + ".stdout")).read_text()
        if manifest["workload_id"] == "tracerv-transport-smoke-v1":
            if tuple(stdout.splitlines()) != tuple(manifest["correctness"]["prefix_lines"]):
                raise ValueError("trace probe correctness marker differs from fixed contract")
            results[name] = {"status": "correct-no-timing"}
        elif manifest["workload_id"] == "tsvc2-portable-s000-v1":
            results[name] = _validate_tsvc2_portable_s000_stdout(
                stdout, manifest, selector=variant.get("selector"))
        elif manifest["workload_id"] in S2102_SCALE_WORKLOADS:
            results[name] = _validate_tsvc_original_s2102_scale_stdout(
                stdout, manifest, selector=variant.get("selector"),
                expected_hash=variant.get("expected_full_array_fnv1a64"))
        elif manifest["workload_id"] in ORIGINAL_PORTABLE_TSVC_WORKLOADS:
            results[name] = _validate_tsvc_original_stdout(
                stdout, manifest, selector=variant.get("selector"))
        elif manifest["workload_id"] in ORIGINAL_PORTABLE_TSVC_BATCH_WORKLOADS:
            results[name] = _validate_tsvc_original_batch_stdout(
                stdout, manifest, selector=name)
        elif manifest["workload_id"] in ORIGINAL_PORTABLE_TSVC_REDUCTION_WORKLOADS:
            results[name] = _validate_tsvc_original_reduction_stdout(
                stdout, manifest, selector=variant.get("selector"))
        else:
            selector = (name if manifest["workload_id"] in INTEGRATED_CAMPAIGN_WORKLOADS
                        else variant.get("selector"))
            results[name] = validate_cycle_stdout(stdout, manifest,
                                                  selector=selector)
    trace_result = None
    if manifest["workload_id"] == "tracerv-transport-smoke-v1":
        trace_path = directory / "trace-test-output.txt"
        if trace_path.is_symlink() or not trace_path.is_file():
            raise ValueError("required raw TracerV capture is missing")
        trace_result = validate_tracerv_test_output(trace_path.read_text(), manifest)
        trace_result["capture_file_sha256"] = sha256(trace_path)
    comparison_groups = {}
    if manifest["workload_id"] in INTEGRATED_CAMPAIGN_WORKLOADS:
        gate_names = {name for name, variant in manifest["variants"].items()
                      if variant["kind"] == "counter-scale"}
        if gate_names != {"counter_scale_start", "counter_scale_end"}:
            raise ValueError("campaign does not contain its fixed pre/post counter gates")
        gates = {name: results[name]["counter_scale"] for name in gate_names}
        if any(gate["status"] != "pass" for gate in gates.values()):
            raise ValueError("campaign target counter-scale gate failed")
        by_case = {}
        for name, variant in manifest["variants"].items():
            for record in results[name]["case_results"]:
                by_case.setdefault(record["case"], {})[variant["role"]] = {
                    "variant": name, **record}
        if set(by_case) != set(manifest["correctness"]["expected_case_ids"]):
            raise ValueError("campaign batch results do not cover their fixed case set")
        case_config = {item["id"]: item for item in manifest["campaign"]["cases"]}
        comparison = {}
        for case, roles in by_case.items():
            if (set(roles) != {"stock", "integrated"}
                    or not all(row["correctness_passed"] and row["raw_cycles"] > 0
                               for row in roles.values())):
                raise ValueError("campaign case lacks matched correct timing and correctness roles")
            comparison[case] = {
                "family": case_config[case]["family"],
                "stock_variant": roles["stock"]["variant"],
                "integrated_variant": roles["integrated"]["variant"],
                "stock_raw_cycles": roles["stock"]["raw_cycles"],
                "integrated_raw_cycles": roles["integrated"]["raw_cycles"],
                "stock_calls": roles["stock"]["calls"],
                "integrated_calls": roles["integrated"]["calls"],
                "correctness_passed": True,
                "generated_code_changed": case_config[case]["generated_code_changed"],
                "measurement_validity": "valid-source-and-target-pre-post-scale-gates",
            }
        batch_id = manifest["campaign"].get("batch_id", "22case")
        comparison_groups[integrated_campaign_group_key(manifest["workload_id"])] = {
            "status": "target-measurements-valid",
            "batch_id": batch_id,
            "case_count": len(comparison),
            "roles": ["stock", "integrated"],
            "timing_valid": True,
            "cycle_counter_basis": "pinned Rocket rdcycle source semantics plus passing per-sample pre/post known-work gates",
            "hardware_cycle_semantics_independently_cross_validated": False,
            "counter_scale_gates": gates,
            "cases": comparison,
        }
    if manifest["workload_id"] == "tsvc-s116-cycle-v1":
        if len({record["output_hash"] for record in results.values()}) != 1:
            raise ValueError("TSVC per-role full-array output hashes differ")
    if manifest["workload_id"] in COMPREHENSIVE_V2_MIXED_WORKLOADS:
        if (set(results) != set(manifest["variants"])
                or len(results) != manifest["correctness"]["expected_role_count"]
                or len({record["output_hash"] for record in results.values()}) != 1):
            raise ValueError("mixed V2 roles are missing or failed the same full-array oracle")
        comparison_groups["mixed_v2"] = {
            "roles": list(results),
            "roles_with_valid_timing": [name for name, record in results.items()
                                        if record["timing_valid"]],
            "roles_without_valid_timing": [name for name, record in results.items()
                                           if not record["timing_valid"]],
            "rows_per_valid_role": {name: record["row_count"]
                                    for name, record in results.items()
                                    if record["timing_valid"]},
            "hardware_cycle_semantics_verified": False,
        }
    if manifest["workload_id"] in STRIDED_MEMORY_INTERACTION_WORKLOADS:
        if (set(results) != set(manifest["variants"])
                or not all(record["correctness_passed"] for record in results.values())
                or len({record["oracle_protocol_sha256"]
                        for record in results.values()}) != 1):
            raise ValueError("strided-memory roles are missing or failed their fixed oracle")
        row_ids = [[(row["kernel"], row["trial"], row["order"], row["repetitions"])
                    for row in record["rows"]] for record in results.values()]
        if any(ids != row_ids[0] for ids in row_ids[1:]):
            raise ValueError("strided-memory roles have unmatched timing rows")
        comparison_groups["strided_memory_interaction"] = {
            "status": "correct-exploratory-cycles", "roles": list(results),
            "kernel_count": len(manifest["measurement"]["kernels"]),
            "rows_per_role": {name: record["row_count"]
                              for name, record in results.items()},
            "timing_valid": False, "hardware_cycle_semantics_verified": False,
            "note": "Per-sample full-array correctness is gated in the runner; timing lacks per-kernel scaling and independent rdcycle certification.",
        }
    if manifest["workload_id"] == "tsvc-s2102-cycle-v1":
        if len(results) != 2 or {record["selector"] for record in results.values()} != {"s2102"}:
            raise ValueError("s2102 requires exactly two fixed selector roles")
        if len({record["output_hash"] for record in results.values()}) != 1:
            raise ValueError("s2102 per-role full-matrix output hashes differ")
    if manifest["workload_id"] == "tsvc-s31111-cycle-v1":
        if set(results) != set(manifest["variants"]) or len(results) != 5:
            raise ValueError("s31111 requires its five fixed selector roles")
        if {record["selector"] for record in results.values()} != {"s31111", "s31111_ref"}:
            raise ValueError("s31111 selector set differs from the fixed contract")
        if (len({record["oracle_result_bits"] for record in results.values()}) != 1
                or len({record["input_fnv1a64"] for record in results.values()}) != 1):
            raise ValueError("s31111 role oracle results differ")
        checksums = [record["checksum_value"] for record in results.values()]
        reference_checksum = checksums[0]
        if (not all(math.isfinite(value) for value in checksums)
                or not all(math.isclose(value, reference_checksum,
                                        rel_tol=1e-7, abs_tol=1e-12)
                           for value in checksums[1:])):
            raise ValueError("s31111 role full-array checksums differ")
    if manifest["workload_id"] == "tsvc-validation-batch-v1":
        comparison_groups.update(_validate_tsvc_validation_batch_groups(manifest, results))
    if manifest["workload_id"] == "tsvc2-portable-s000-v1":
        if len(results) != len(manifest["variants"]) or len({r["output_hash"] for r in results.values()}) != 1:
            raise ValueError("portable TSVC role outputs differ or a role is missing")
        comparison_groups["s000"] = {
            "status": "correct-exploratory-cycles",
            "roles": list(results),
            "timing_valid": False,
            "note": "One sample per role; cycle semantics and repeatability are not validated.",
        }
    if manifest["workload_id"] in SHORTTRIP_DIRECT_STRIDED_WORKLOADS:
        if set(results) != set(manifest["variants"]):
            raise ValueError("short-trip comparison is missing a fixed compiler role")
        comparison_groups["direct-strided-shorttrip"] = {
            "status": "correct-exploratory-cycles",
            "roles": list(results),
            "kernel_count": len(manifest["measurement"]["kernels"]),
            "row_count": sum(record["row_count"] for record in results.values()),
            "timing_valid": False,
            "note": "Five within-boot trials; no target counter-scale gate and rdcycle semantics remain unverified.",
        }
    if manifest["workload_id"] in N24_DIRECT_STRIDED_WORKLOADS:
        if set(results) != set(manifest["variants"]):
            raise ValueError("N=24 comparison is missing a fixed compiler role")
        passed = all(record["correctness_passed"] for record in results.values())
        scale_passed = all(
            all(scale["status"] == "pass" for scale in record["counter_scale"])
            for record in results.values())
        comparison_groups["direct-strided-request-n24"] = {
            "status": ("correct-exploratory-cycles" if scale_passed
                       else "correctness-only-counter-scale-failed"),
            "roles": list(results), "kernel_count": len(manifest["measurement"]["kernels"]),
            "row_count": sum(record["row_count"] for record in results.values()),
            "correctness_passed": passed, "counter_scale_passed": scale_passed,
            "timing_valid": False, "performance_claim_allowed": False,
            "note": "Counter scaling is a necessary gate only; target rdcycle semantics and repeatability still require independent validation.",
        }
    if manifest["workload_id"] in ORIGINAL_PORTABLE_TSVC_WORKLOADS:
        if len(results) != len(manifest["variants"]):
            raise ValueError("original TSVC role outputs differ or a role is missing")
        kernel = manifest["dimensions"]["kernel"]
        if manifest["workload_id"] == "tsvc-original-s2102-scalar-iv-boundary-v1":
            # This contract intentionally compares two compile-time trip counts.
            # Each trip count has its own full-array oracle, so outputs must
            # agree within N, not across N=23 and N=24.
            for n in (23, 24):
                group = {name: record for name, record in results.items()
                         if name.startswith(f"n{n}-")}
                if (len(group) != 3
                        or len({record["output_hash"] for record in group.values()}) != 1):
                    raise ValueError(f"s2102 N={n} role outputs differ or a role is missing")
                scale_passed = all(record["counter_scale"]["status"] == "pass"
                                   for record in group.values())
                comparison_groups[f"{kernel}-N{n}"] = {
                    "status": "counter-scale-passed" if scale_passed else "counter-scale-failed",
                    "roles": list(group), "counter_scale_passed": scale_passed,
                    "performance_claim_allowed": False,
                    "note": "Passing 1x/2x/4x scaling is a progression/completion gate, not certification of rdcycle semantics or a performance claim.",
                }
        else:
            if len({r["output_hash"] for r in results.values()}) != 1:
                raise ValueError("original TSVC role outputs differ or a role is missing")
            if manifest["workload_id"] in S2102_SCALE_WORKLOADS:
                scale_passed = all(record["counter_scale"]["status"] == "pass"
                                   for record in results.values())
                comparison_groups[kernel] = {
                    "status": "counter-scale-passed" if scale_passed else "counter-scale-failed",
                    "roles": list(results), "counter_scale_passed": scale_passed,
                    "performance_claim_allowed": False,
                    "note": "Passing 1x/2x/4x scaling is a progression/completion gate, not certification of rdcycle semantics or a performance claim.",
                }
            else:
                comparison_groups[kernel] = {
                    "status": "correct-exploratory-cycles",
                    "roles": list(results),
                    "timing_valid": False,
                    "note": "One sample per role; cycle semantics and repeatability are not validated.",
                }
    if manifest["workload_id"] in ORIGINAL_PORTABLE_TSVC_REDUCTION_WORKLOADS:
        kernel = manifest["dimensions"]["kernel"]
        comparison_groups[kernel] = _validate_tsvc_original_reduction_roles(manifest, results)
    if manifest["workload_id"] in ORIGINAL_PORTABLE_TSVC_BATCH_WORKLOADS:
        if set(results) != set(manifest["variants"]):
            raise ValueError("portable TSVC batch is missing a fixed kernel/role executable")
        for kernel, expected_roles in manifest["correctness"]["role_sets"].items():
            records = {name: record for name, record in results.items()
                       if record["kernel"] == kernel}
            if ({record["role"] for record in records.values()} != set(expected_roles)
                    or len({record["output_hash"] for record in records.values()}) != 1):
                raise ValueError("portable TSVC batch roles disagree for " + kernel)
            comparison_groups[kernel] = {
                "status": "correct-exploratory-cycles",
                "roles": expected_roles,
                "timing_valid": False,
                "note": "One target invocation per role; cycle semantics and repeatability are not validated.",
            }
    if manifest["workload_id"] == "tsvc-s114-direct-strided-cycle-v1":
        if (set(results) != set(manifest["variants"])
                or len({record["output_hash"] for record in results.values()}) != 1):
            raise ValueError("s114 variants do not match the fixed full-array oracle")
        valid_roles = [name for name, record in results.items() if record["timing_valid"]]
        comparison_groups["s114"] = {
            "status": "complete" if len(valid_roles) == len(results) else "partial",
            "roles_with_valid_timing": valid_roles,
            "roles_without_timing": [name for name in results if name not in valid_roles],
            "comparison_usable": len(valid_roles) >= 2,
            "trials_per_role": 1,
        }
    if manifest["workload_id"] == "s114-bounded-cycle-v1":
        role_names = list(results)
        if len(results) != len(manifest["variants"]):
            raise ValueError("s114 bounded role set differs from fixed contract")
        rows_by_role = [results[name]["rows"] for name in role_names]
        reference_checksums = [row["checksum"] for row in rows_by_role[0]]
        if any([row["checksum"] for row in rows] != reference_checksums
               for rows in rows_by_role[1:]):
            raise ValueError("s114 bounded full-array checksum rows differ across roles")
        valid_roles = [name for name in role_names if results[name]["timing_valid"]]
        comparison_groups["s114-bounded"] = {
            "status": "complete" if len(valid_roles) == len(results) else "partial",
            "roles_with_valid_timing": valid_roles,
            "roles_without_timing": [name for name in role_names if name not in valid_roles],
            "comparison_usable": len(valid_roles) >= 2,
            "rows_per_role": len(reference_checksums),
        }
    if manifest["workload_id"] == "integer-divrem-cost-sensitivity-v1":
        records = list(results.values())
        if len(records) != len(manifest["variants"]):
            raise ValueError("DIV/REM role count differs from fixed contract")
        if (not all(record["post_oracle"] for record in records)
                or len({record["correctness_line"] for record in records}) != 1):
            raise ValueError("DIV/REM roles did not pass the same pre/post correctness oracle")
        row_ids = [[(row["kernel"], row["sample"], row["order"], row["calls"])
                    for row in record["rows"]] for record in records]
        if any(ids != row_ids[0] for ids in row_ids[1:]):
            raise ValueError("DIV/REM roles have unmatched timing rows")
    if manifest["workload_id"] in DIVREM_V2_WORKLOADS:
        comparison_groups = validate_integer_divrem_v2_groups(manifest, results)
    if manifest["workload_id"] in DIVREM_N12_WORKLOADS:
        records = list(results.values())
        if (len(records) != len(manifest["variants"])
                or not all(record["post_oracle"] for record in records)):
            raise ValueError("N12 DIV/REM roles did not all pass their correctness oracles")
        if len({record["correctness_line"] for record in records}) != 1:
            raise ValueError("N12 DIV/REM pair has mismatched input/oracle identities")
        row_ids = [[(row["mode"], row["kernel"], row["sample"], row["order"], row["calls"])
                    for row in record["rows"]] for record in records]
        if any(ids != row_ids[0] for ids in row_ids[1:]):
            raise ValueError("N12 DIV/REM roles have unmatched timing rows")
        comparison_groups["N12"] = _n12_comparison_summary(results)
    if manifest["workload_id"] == "arithmetic-autovec-boundary-cycle-v2":
        records = list(results.values())
        if len(records) != 2 or len({record["correctness_line"] for record in records}) != 1:
            raise ValueError("arithmetic candidate pair did not pass the same correctness oracle")
        row_ids = [
            [(row["kernel"], row["sample"], row["order"], row["calls"])
             for row in record["rows"]]
            for record in records
        ]
        if row_ids[0] != row_ids[1]:
            raise ValueError("arithmetic candidate pair has unmatched timing rows")
    probe_path = directory / "probe.txt"
    probe_hash_path = directory / "probe.sha256"
    probe_fields = probe_hash_path.read_text().split()
    if len(probe_fields) != 2 or not re.fullmatch(r"[0-9a-f]{64}", probe_fields[0]):
        raise ValueError("malformed RVV probe hash receipt")
    probe_sha = probe_fields[0]
    return {"guest_results": results, "comparison_groups": comparison_groups,
            "trace_transport": trace_result,
            "probe_text": probe_path.read_text(),
            "probe_sha256": probe_sha, "cpuinfo": (directory / "cpuinfo.txt").read_text(),
            "uname": (directory / "uname.txt").read_text()}


def validate_execution(plan: dict, image: dict, completion: dict, preflight: dict,
                       postflight: dict, uart: str, guest_result: Path,
                       collected_sha256: dict[str, str] | None = None) -> dict:
    """Fail-closed validation of manager/image/guest success and clean shutdown."""
    identity = plan["identity"]
    if plan.get("schema") != "saturn-generic-c-stage-v1":
        raise ValueError("unsupported generic lane stage")
    if (image.get("image_id") != plan["image_id"]
            or image.get("plan_sha256") != stage_plan_sha256(plan)):
        raise ValueError("image receipt differs from the staged plan")
    if image.get("bootbinary_sha256") != plan["expected_bootbinary_sha256"]:
        raise ValueError("image uses a different accepted bootbinary")
    expected_completion = {
        "backend": "fpga", "task": "runworkload", "returncode": 0,
        "image_id": plan["image_id"], "worker_id": plan["worker_id"],
        "worker_lease_held": True, "agfi": AGFI, "driver_sha256": DRIVER_SHA,
        "vlen_bits": 256,
    }
    if any(completion.get(key) != value for key, value in expected_completion.items()):
        raise ValueError("manager completion is not a successful accepted-target run")
    if (preflight.get("read_only") is not True or preflight.get("reservation_held_after_check") is not False
            or preflight.get("platform_sha256") != identity["platform_sha256"]
            or preflight.get("worker", {}).get("idle") is not True
            or preflight.get("worker", {}).get("instance_id") != plan["worker_id"]
            or preflight.get("worker", {}).get("agfi") != AGFI
            or preflight.get("worker", {}).get("driver_sha256") != DRIVER_SHA):
        raise ValueError("preflight receipt does not match the accepted worker")
    started, finished, checked = (completion.get("started_at"), completion.get("finished_at"),
                                  preflight.get("checked_at"))
    if any(type(value) not in (int, float) or not math.isfinite(value)
           for value in (started, finished, checked)):
        raise ValueError("manager timestamps are invalid")
    if not checked <= started <= checked + 300 or finished < started:
        raise ValueError("preflight expired or manager task timestamps are inconsistent")
    if (postflight.get("read_only") is not True or postflight.get("reservation_held_after_check") is not False
            or postflight.get("worker", {}).get("idle") is not True
            or postflight.get("platform_sha256") != identity["platform_sha256"]
            or postflight.get("worker", {}).get("instance_id") != plan["worker_id"]
            or postflight.get("worker", {}).get("agfi") != AGFI
            or postflight.get("worker", {}).get("driver_sha256") != DRIVER_SHA):
        raise ValueError("postflight did not verify clean worker release")
    passes = SIM_PASS.findall(uart)
    if (len(passes) != 1 or "*** FAILED ***" in uart or "Kernel panic" in uart
            or "reboot: Power down" not in uart):
        raise ValueError("simulation UART does not show one clean completion and shutdown")
    progress = validate_guest_progress_markers(
        uart, identity, fixed_manifest(identity["workload_id"]))
    guest = validate_guest_result(guest_result, identity)
    if identity["workload_id"] == "s114-bounded-cycle-v1":
        for name, role_progress in progress["roles"].items():
            role_result = guest["guest_results"][name]
            expected = [row["checksum"] for row in role_result["rows"]]
            observed = [event["checksum"] for event in role_progress["benchmark_progress"]
                        if event["phase"] == "kernel-complete"]
            gate_event = next(event["phase"] for event in role_progress["benchmark_progress"]
                              if event["phase"].startswith("counter-gate-"))
            if (observed != expected
                    or (gate_event == "counter-gate-pass") != role_result["timing_valid"]):
                raise ValueError("UART kernel-completion checksums differ from guest result rows")
    if identity["workload_id"] == "s114-sequence-isolation-v1":
        parsed = guest["guest_results"][next(iter(fixed_manifest(
            identity["workload_id"])["variants"]))]
        expected = ([{"case": "main-entry", "status": "entered"}]
                    + [{"case": case, "status": status}
                       for case_result in parsed["case_results"]
                       for case, status in ((case_result["case"], "start"),
                                            (case_result["case"], case_result["status"]))]
                    + [{"case": "all", "status": "complete",
                        "failed_cases": parsed["failed_cases"]}])
        for name, role_progress in progress["roles"].items():
            if role_progress["benchmark_progress"] != expected:
                raise ValueError("UART s114 isolation markers do not match the fixed case order")
            role_result = guest["guest_results"][name]
            if role_result.get("case_results") != parsed["case_results"] \
                    or role_result.get("failed_cases") != parsed["failed_cases"]:
                raise ValueError("s114 isolation guest stdout case results differ from UART")
    if identity["workload_id"] in S114_TAIL_SWEEP_WORKLOADS:
        parsed = guest["guest_results"][next(iter(fixed_manifest(
            identity["workload_id"])["variants"]))]
        expected = ([{"phase": "main-entry", "status": "entered"}]
                    + [{"outer": count, "status": status}
                       for case in parsed["case_results"]
                       for count, status in ((case["outer"], "start"),
                                             (case["outer"], case["status"]))]
                    + [{"phase": "complete", "failed_cases": parsed["failed_cases"]}])
        for name, role_progress in progress["roles"].items():
            if role_progress["benchmark_progress"] != expected:
                raise ValueError("UART s114 tail-sweep markers do not match the fixed case order")
            role_result = guest["guest_results"][name]
            if role_result.get("case_results") != parsed["case_results"] \
                    or role_result.get("failed_cases") != parsed["failed_cases"]:
                raise ValueError("s114 tail-sweep guest stdout case results differ from UART")
    if identity["workload_id"] == "tracerv-transport-smoke-v1":
        if collected_sha256 is None:
            raise ValueError("trace smoke requires manager-bound guest/UART/trace hashes")
        if collected_sha256.get("trace_capture") != guest["trace_transport"]["capture_file_sha256"]:
            raise ValueError("manager trace digest differs from the validated raw capture")
    probe_expected = plan["overlay_sha256"]["root/saturn-generic-c/rvv-probe"]
    probe = validate_probe({"status": "0", "result.txt": guest["probe_text"],
                            "binary.sha256": (guest_result / "probe.sha256").read_text(),
                            "cpuinfo.txt": guest["cpuinfo"]}, probe_expected, uart, True)
    if guest["probe_sha256"] != probe_expected:
        raise ValueError("guest RVV probe binary differs from the staged image")
    if collected_sha256 is not None:
        expected_hash_fields = ({"guest_result", "uart", "trace_capture"}
                                if identity["workload_id"] == "tracerv-transport-smoke-v1"
                                else {"guest_result", "uart"})
        if set(collected_sha256) != expected_hash_fields:
            raise ValueError("collection digest fields differ from the fixed contract")
        for value in collected_sha256.values():
            if not re.fullmatch(r"[0-9a-f]{64}", value):
                raise ValueError("invalid collection digest")
    result_status = "correct-clean-shutdown"
    correctness_passed = None
    if identity["workload_id"] == "s114-sequence-isolation-v1":
        isolation_result = next(iter(guest["guest_results"].values()))
        correctness_passed = isolation_result["correctness_passed"]
        result_status = ("correctness-diagnostic-clean-shutdown" if correctness_passed
                         else "diagnostic-correctness-failure-clean-shutdown")
    if identity["workload_id"] in S114_TAIL_SWEEP_WORKLOADS:
        tail_result = next(iter(guest["guest_results"].values()))
        correctness_passed = tail_result["correctness_passed"]
        result_status = ("correctness-diagnostic-clean-shutdown" if correctness_passed
                         else "diagnostic-correctness-failure-clean-shutdown")
    return {
        "schema": "saturn-generic-c-result-v1", "status": result_status,
        "workload_id": identity["workload_id"], "image_id": plan["image_id"],
        "worker_id": plan["worker_id"], "variant_elf_sha256": plan["bundle"]["elf_sha256"],
        "target_cycles": guest["guest_results"], "rvv_probe": probe,
        "trace_transport": guest["trace_transport"],
        "guest_progress": progress,
        "whole_boot_cycles": int(passes[0]),
        "timing_scope": "microbenchmark target rdcycle; whole-boot count is context only",
        "hardware_cycle_semantics_verified": False,
        "performance_claim_allowed": False,
        "comparison_groups": guest["comparison_groups"],
        "raw_manager_receipt_sha256": collected_sha256 or {},
        "clean_shutdown": True,
        **({"correctness_passed": correctness_passed} if correctness_passed is not None else {}),
    }
