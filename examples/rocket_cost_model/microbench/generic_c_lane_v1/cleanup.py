"""Remove worker copies of a completed, exact generic-C FireSim image.

The manager rootfs and stage receipts are retained. This is an image-cache
maintenance command; it does not authorize a workload build or dispatch.
"""
from __future__ import annotations

import argparse
import inspect
import json
from pathlib import Path
import re
import shlex
import subprocess
import sys
import time

from examples.rocket_cost_model.saturn_spec.bundle import AGFI, DRIVER_SHA
from examples.rocket_cost_model.saturn_spec.execution import ssh_args
from examples.rocket_cost_model.saturn_spec.platform import preflight
from examples.rocket_cost_model.microbench.generic_c_lane_v1 import adapter
from examples.rocket_cost_model.saturn_space import SCRIPT as WORKER_REMOVE_SCRIPT


def _stage_allowlist(plan: dict) -> list[str]:
    workload_id = plan["identity"]["workload_id"]
    current_name = plan["name"]
    prior = plan.get("prior_generated_workloads", ())
    parameters = inspect.signature(adapter.stage_workload_allowlist).parameters
    if "prior_names" in parameters:
        return adapter.stage_workload_allowlist(workload_id, current_name, prior)
    return [*adapter.stage_workload_allowlist(workload_id, current_name), *prior]


def _read(path: Path) -> dict:
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"missing or unsafe stage receipt: {path.name}")
    return json.loads(path.read_text())


def cleanup_request(plan: dict, image: dict) -> dict:
    """Build a worker request for only the stage's receipt-bound image."""
    if plan.get("identity", {}).get("worker_id") != plan.get("worker_id"):
        raise ValueError("generic stage worker identities disagree")
    if not isinstance(plan.get("worker_id"), str) or not re.fullmatch(
            r"i-[0-9a-f]{17}", plan["worker_id"]):
        raise ValueError("generic stage worker ID is malformed")
    if (plan.get("identity", {}).get("agfi") != AGFI
            or plan.get("identity", {}).get("driver_sha256") != DRIVER_SHA):
        raise ValueError("generic stage is not bound to the accepted Saturn target")
    rootfs = Path(image["rootfs"])
    if rootfs.is_symlink() or not rootfs.name.endswith(".img"):
        raise ValueError("manager image path is unsafe")
    return {
        "root": "/home/ubuntu/sim_slot_0",
        "mode": "remove",
        # The guest may have changed ext4 metadata; the exact manager hash and
        # exact generated filename remain bound before the worker copy is removed.
        "allow_modified": True,
        "worker": {
            "sdk": adapter.SDK,
            "instance": plan["worker_id"],
            "agfi": AGFI,
            "driver": DRIVER_SHA,
        },
        "images": [{"name": plan["name"] + "0-" + rootfs.name,
                     "sha256": image["rootfs_sha256"]}],
    }


def _check_completion(stage: Path, plan: dict, image: dict) -> None:
    plan_hash = adapter.sha256(stage / "plan.json")
    image_receipt_hash = adapter.sha256(stage / "image-receipt.json")
    for filename, task in (("infrasetup-completion.json", "infrasetup"),
                           ("runworkload-completion.json", "runworkload")):
        started = _read(stage / f"{task}.started.json")
        receipt = _read(stage / filename)
        expected = {"task": task, "image_id": plan["image_id"],
                    "worker_id": plan["worker_id"], "agfi": AGFI,
                    "driver_sha256": DRIVER_SHA,
                    "plan_sha256": plan_hash,
                    "image_receipt_sha256": image_receipt_hash}
        if (any(started.get(key) != value for key, value in expected.items())
                or started.get("worker_lease_held") is not True
                or any(receipt.get(key) != value for key, value in expected.items())
                or receipt.get("returncode") != 0):
            raise ValueError(f"{task} completion does not bind a successful exact stage")
    post = _read(stage / "postflight.json")
    worker = post.get("worker", {})
    if (worker.get("idle") is not True or worker.get("instance_id") != plan["worker_id"]
            or worker.get("agfi") != AGFI or worker.get("driver_sha256") != DRIVER_SHA):
        raise ValueError("stage has no matching idle postflight")


def cleanup_completed_stage(stage: Path, receipt_out: Path) -> dict:
    stage = Path(stage).resolve(strict=True)
    if receipt_out.exists() or receipt_out.is_symlink():
        raise FileExistsError("cleanup receipt path already exists")
    plan = adapter.verify_stage(stage)
    image = _read(stage / "image-receipt.json")
    if (image.get("image_id") != plan["image_id"]
            or image.get("plan_sha256") != adapter.sha256(stage / "plan.json")
            or image.get("runtime_sha256") != plan["runtime_sha256"]):
        raise ValueError("image receipt does not bind the verified stage")
    for key in ("rootfs", "bootbinary"):
        path = Path(image[key])
        if path.is_symlink() or not path.is_file() or adapter.sha256(path) != image[key + "_sha256"]:
            raise ValueError(f"manager image artifact changed: {key}")
    if image["bootbinary_sha256"] != plan["expected_bootbinary_sha256"]:
        raise ValueError("image does not use the accepted bootbinary")
    _check_completion(stage, plan, image)

    allowed = _stage_allowlist(plan)
    site = adapter.verify_platform(Path(plan["platform_path"]), allowed_workload=allowed)
    before = preflight(Path(plan["platform_path"]), allowed_workload=allowed)
    if (before.get("read_only") is not True
            or before.get("reservation_held_after_check") is not False
            or before.get("worker", {}).get("idle") is not True
            or before.get("worker", {}).get("instance_id") != plan["worker_id"]
            or before.get("worker", {}).get("agfi") != AGFI
            or before.get("worker", {}).get("driver_sha256") != DRIVER_SHA):
        raise ValueError("fresh read-only worker preflight does not match the completed stage")

    started = {"schema": "saturn-generic-c-cleanup-start-v1", "status": "started",
               "image_id": plan["image_id"], "worker_id": plan["worker_id"],
               "plan_sha256": adapter.sha256(stage / "plan.json"),
               "image_receipt_sha256": adapter.sha256(stage / "image-receipt.json"),
               "preflight": before, "started_at": time.time()}
    started_path = receipt_out.with_suffix(receipt_out.suffix + ".started")
    with started_path.open("x") as stream:
        stream.write(json.dumps(started, indent=2) + "\n")

    request = cleanup_request(plan, image)
    worker_command = ("flock -n /home/ubuntu/rocket-runtime.lock python3 -c "
                      + shlex.quote(WORKER_REMOVE_SCRIPT) + " "
                      + shlex.quote(json.dumps(request)))
    worker_output = subprocess.check_output(ssh_args(site) + [worker_command], text=True, timeout=300)
    worker_result = json.loads(worker_output)
    if worker_result.get("status") != "worker_copies_removed":
        raise RuntimeError("worker cleanup did not return the expected result")
    after = preflight(Path(plan["platform_path"]), allowed_workload=allowed)
    after_worker = after.get("worker", {})
    if (after.get("read_only") is not True or after.get("reservation_held_after_check") is not False
            or after_worker.get("idle") is not True
            or after_worker.get("instance_id") != plan["worker_id"]
            or after_worker.get("agfi") != AGFI
            or after_worker.get("driver_sha256") != DRIVER_SHA):
        raise RuntimeError("post-cleanup worker identity/idle check failed")
    removed = sum(item.get("removed_bytes", 0) for item in worker_result.get("images", []))
    receipt = {
        "schema": "saturn-generic-c-exact-cleanup-v1", "status": "completed",
        "image_id": plan["image_id"], "worker_id": plan["worker_id"],
        "manager_image_preserved": True, "manager_image_sha256": image["rootfs_sha256"],
        "worker_cleanup": worker_result, "worker_bytes_removed": removed,
        "preflight_before": before, "preflight_after": after,
        "plan_sha256": adapter.sha256(stage / "plan.json"),
        "image_receipt_sha256": adapter.sha256(stage / "image-receipt.json"),
        "cleaned_at": time.time(),
    }
    with receipt_out.open("x") as stream:
        stream.write(json.dumps(receipt, indent=2) + "\n")
    return receipt


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", type=Path, required=True)
    parser.add_argument("--receipt-out", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(cleanup_completed_stage(args.stage, args.receipt_out), indent=2))


if __name__ == "__main__":
    main()
