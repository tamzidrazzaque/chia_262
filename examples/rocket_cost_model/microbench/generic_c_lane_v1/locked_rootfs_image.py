"""Construct one generic-C overlay from the accepted rootfs without base builds.

This is a deliberately narrow FireMarshal entry point for fixed original
portable TSVC workloads. It invokes FireMarshal's existing makeImage action
for a leaf config whose only base dependency is the hash-locked accepted
rootfs. It never runs the inherited br-base/Buildroot/trigger task graph.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time


MODE = "locked-rootfs-overlay-v1"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def resolve_pinned_firemarshal(chipyard_root: Path, base_rootfs: Path) -> tuple[Path, str]:
    """Find the FireMarshal checkout containing the accepted rootfs and bind it
    to the submodule commit recorded by the platform-pinned Chipyard checkout.
    """
    chipyard_root = Path(chipyard_root).resolve()
    base_rootfs = Path(base_rootfs).resolve()
    # The accepted rootfs is .../software/firemarshal/images/firechip/br-base/..
    if len(base_rootfs.parents) < 4:
        raise ValueError("accepted rootfs path cannot identify its FireMarshal root")
    firemarshal_root = base_rootfs.parents[3]
    expected = subprocess.check_output(
        ["git", "-C", str(chipyard_root), "rev-parse", "HEAD:software/firemarshal"],
        text=True).strip()
    actual = subprocess.check_output(
        ["git", "-C", str(firemarshal_root), "rev-parse", "HEAD"],
        text=True).strip()
    if not re.fullmatch(r"[0-9a-f]{40}", expected) or actual != expected:
        raise ValueError("FireMarshal checkout differs from pinned Chipyard gitlink")
    if not (firemarshal_root / "marshal").is_file():
        raise ValueError("pinned FireMarshal checkout is unavailable")
    return firemarshal_root, actual


def configure_leaf_image(config, name: str, rootfs: Path, image_dir: Path) -> Path:
    """Strip inherited build hooks and keep only the accepted-rootfs overlay."""
    if config.get("name") != name or config.get("base") != "br-base.json":
        raise ValueError("staged descriptor changed from the reviewed generic base")
    if "builder" not in config or "runSpec" not in config:
        raise ValueError("FireMarshal base did not provide the guest run-script builder")
    run_spec = config["runSpec"]
    if (getattr(run_spec, "command", None) != "sh /root/saturn-generic-c/run.sh"
            or getattr(run_spec, "path", None) is not None):
        raise ValueError("guest command differs from the fixed generic-C runner")
    config["base-img"] = Path(rootfs)
    config["base-deps"] = []
    config["img-hardcoded"] = False
    config["img"] = Path(image_dir) / name / (name + ".img")
    config["use-parent-bin"] = False

    # ConfigManager applies br-base.json so the distro's RunSpec image builder
    # is available. Drop all inherited host, compiler, kernel, firmware, and
    # base-file inputs: these already exist in the accepted rootfs and must
    # not become task dependencies or be overlaid again.
    keep = {
        "name", "cfg-file", "workdir", "out-dir", "img", "img-hardcoded",
        "img-sz", "base-img", "base-deps", "runSpec", "builder", "overlay",
        "rootfs-size", "mem", "cpus", "use-parent-bin", "nodisk", "launch",
    }
    for key in list(config.keys()):
        if key not in keep:
            del config[key]
    if any(key in config for key in
           ("host-init", "post-bin", "guest-init", "linux", "firmware", "files",
            "bin", "dwarf", "base-bin", "base-dwarf", "base")):
        raise ValueError("protected base build hook survived leaf-image filtering")
    image_path = Path(config["img"]).resolve()
    if image_path == Path(rootfs).resolve() or Path(rootfs).resolve() in image_path.parents:
        raise ValueError("workload image output is inside the accepted base rootfs")
    return image_path


def validate_image_graph(tasks: list[dict], image_path: Path,
                         base_rootfs: Path, overlay_path: Path) -> dict:
    """Reject an action graph that can touch any target except the new image."""
    image_path = Path(image_path).resolve()
    base_rootfs = Path(base_rootfs).resolve()
    overlay_path = Path(overlay_path).resolve()
    if image_path == base_rootfs:
        raise ValueError("workload image target aliases the accepted base rootfs")
    named = {task.get("name"): task for task in tasks}
    target = named.get(str(image_path))
    if target is None or target.get("targets") != [image_path]:
        raise ValueError("FireMarshal graph lacks the exact workload image target")
    if target.get("task_dep", []):
        raise ValueError("workload image unexpectedly depends on a build task")
    if base_rootfs not in {Path(item).resolve() for item in target.get("file_dep", [])}:
        raise ValueError("accepted rootfs is not an explicit image input")
    actions = target.get("actions", [])
    action_functions = [item[0] for item in actions if isinstance(item, tuple)]
    if not action_functions or getattr(action_functions[-1], "__name__", "") != "makeImage":
        raise ValueError("workload image target is not FireMarshal makeImage")
    calc_names = target.get("calc_dep", [])
    if len(calc_names) != 1:
        raise ValueError("workload image must have exactly one overlay dependency scan")
    calc = named.get(calc_names[0])
    if calc is None or calc.get("task_dep", []):
        raise ValueError("overlay dependency scan has an unexpected task dependency")
    calc_actions = [item[0] for item in calc.get("actions", []) if isinstance(item, tuple)]
    if len(calc_actions) != 1 or getattr(calc_actions[0], "__name__", "") != "fileDeps":
        raise ValueError("overlay dependency scan is not FireMarshal fileDeps")
    calc_action = [item for item in calc.get("actions", []) if isinstance(item, tuple)][0]
    calc_args = calc_action[1]
    if (not isinstance(calc_args, (list, tuple)) or len(calc_args) != 2
            or Path(calc_args[0]).resolve() != overlay_path or calc_args[1] is not None):
        raise ValueError("overlay dependency scan differs from the exact staged overlay")

    # No task in this isolated graph may write the accepted base or any
    # protected compiler, Linux, trigger, driver, SDK, or FPGA artifact. The
    # only requested task is the workload image; unreferenced helper tasks
    # added by FireMarshal are not run.
    all_targets = [Path(path).resolve() for task in tasks
                   for path in task.get("targets", [])]
    if base_rootfs in all_targets:
        raise ValueError("accepted base rootfs appears as a build target")
    for dep in target.get("task_dep", []) + calc.get("task_dep", []):
        if dep not in named:
            raise ValueError("image graph contains an unresolved task dependency")
    return {
        "requested_target": str(image_path),
        "target_file_dependencies": sorted(str(Path(item).resolve())
                                            for item in target.get("file_dep", [])),
        "target_task_dependencies": target.get("task_dep", []),
        "overlay_calc_dependencies": calc_names,
        "overlay_path": str(overlay_path),
        "overlay_file_list_is_absent": True,
        "unreferenced_task_names": sorted(
            str(task.get("name")) for task in tasks
            if task.get("name") not in {str(image_path), *calc_names}),
        "accepted_base_is_input_only": True,
        "accepted_base_is_build_target": False,
    }


def build(stage: Path, plan_only: bool = False) -> dict:
    """Build and receipt a workload image using only the pinned rootfs copy.

    With ``plan_only`` set, resolve and validate FireMarshal's exact action
    graph but do not execute any actions. This lets the manager gate inspect
    the leaf image target before the first write.
    """
    from examples.rocket_cost_model.microbench.generic_c_lane_v1 import adapter

    stage = Path(stage).resolve()
    plan = adapter.verify_stage(stage)
    if plan.get("image_build_mode") != MODE:
        raise ValueError("stage is not admitted for locked-rootfs image construction")
    if plan["identity"]["workload_id"] not in adapter.LOCKED_ROOTFS_OVERLAY_WORKLOADS:
        raise ValueError("locked-rootfs image path is restricted to fixed admitted overlay workloads")
    receipt_path = stage / "image-receipt.json"
    if receipt_path.exists():
        raise ValueError("stage image receipt already exists; use a fresh stage")

    platform = adapter.verify_platform(
        Path(plan["platform_path"]),
        allowed_workload=adapter.stage_workload_allowlist(
            plan["identity"]["workload_id"], plan["name"],
            plan.get("prior_generated_workloads", ())))
    base_entry = platform["artifacts"]["base_rootfs"]
    base_rootfs = Path(base_entry["path"])
    if (base_rootfs.is_symlink() or not base_rootfs.is_file()
            or _sha256(base_rootfs) != plan["locked_base_rootfs_sha256"]
            or base_entry["sha256"] != plan["locked_base_rootfs_sha256"]):
        raise ValueError("accepted rootfs differs from the stage-bound platform lock")
    base_rootfs = base_rootfs.resolve()
    bootbinary = Path(platform["artifacts"]["base_bootbinary"]["path"])
    if (bootbinary.is_symlink() or not bootbinary.is_file()
            or _sha256(bootbinary) != plan["expected_bootbinary_sha256"]):
        raise ValueError("accepted bootbinary differs from the stage")
    bootbinary = bootbinary.resolve()

    firemarshal_root, firemarshal_head = resolve_pinned_firemarshal(
        Path(platform["chipyard_root"]), base_rootfs)
    sys.path.insert(0, str(firemarshal_root))
    import wlutil
    from wlutil.config import ConfigManager
    from wlutil.build import addDep, doitLoader
    from doit.doit_cmd import DoitMain

    image_dir = stage / "firemarshal-images"
    mount_dir = stage / "firemarshal-mount"
    image_dir.mkdir(mode=0o700, exist_ok=True)
    os.environ["MARSHAL_IMAGE_DIR"] = str(image_dir)
    os.environ["MARSHAL_MOUNT_DIR"] = str(mount_dir)
    os.environ["MARSHAL_FIRESIM_DIR"] = str(Path(plan["firesim_dir"]).resolve())
    wlutil.initialize()
    if (wlutil.getOpt("image-dir").resolve() != image_dir.resolve()
            or wlutil.getOpt("mount-dir").resolve() != mount_dir.resolve()
            or wlutil.getOpt("firesim-dir").resolve() != Path(plan["firesim_dir"]).resolve()):
        raise ValueError("FireMarshal output or FireSim roots differ from the stage binding")
    manager = ConfigManager([stage / "workload.json"],
                           [stage, wlutil.getOpt("workdir-builtin")])
    config = manager["workload.json"]
    image_path = configure_leaf_image(config, plan["name"], base_rootfs, image_dir)
    if image_path.exists() or image_path.is_symlink():
        raise ValueError("workload image target already exists")

    loader = doitLoader()
    loader.workloads = []
    addDep(loader, config)
    graph_receipt = validate_image_graph(
        loader.workloads, image_path, base_rootfs, Path(config["overlay"]))
    before_base_sha = _sha256(base_rootfs)
    if plan_only:
        return {
            "stage": str(stage),
            "plan_sha256": adapter.sha256(stage / "plan.json"),
            "platform_sha256": plan["platform_sha256"],
            "workload_descriptor_sha256": adapter.sha256(stage / "workload.json"),
            "workload_image": str(image_path),
            "accepted_rootfs_sha256": before_base_sha,
            "accepted_bootbinary_sha256": adapter.sha256(bootbinary),
            "firemarshal_root": str(firemarshal_root),
            "firemarshal_head": firemarshal_head,
            "action_graph": graph_receipt,
            "build_started": False,
        }
    result = DoitMain(loader).run([str(image_path)])
    if result != 0:
        raise RuntimeError(f"FireMarshal workload image task failed with status {result}")
    after_base_sha = _sha256(base_rootfs)
    if before_base_sha != after_base_sha or after_base_sha != plan["locked_base_rootfs_sha256"]:
        raise RuntimeError("accepted base rootfs changed during workload image construction")

    image = adapter.verify_image(stage, image_path, bootbinary)
    image["construction"] = {
        "mode": MODE,
        "firemarshal_root": str(firemarshal_root),
        "firemarshal_head": firemarshal_head,
        "builder_sha256": _sha256(Path(__file__)),
        "base_rootfs_sha256_before": before_base_sha,
        "base_rootfs_sha256_after": after_base_sha,
        "action_graph": graph_receipt,
    }
    image["plan_sha256"] = adapter.sha256(stage / "plan.json")
    with receipt_path.open("x") as stream:
        json.dump(image, stream, indent=2)
        stream.write("\n")
    return image


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage", required=True, type=Path)
    parser.add_argument("--plan-only", action="store_true",
                        help="validate the exact FireMarshal graph without running it")
    args = parser.parse_args()
    print(json.dumps(build(args.stage, plan_only=args.plan_only), indent=2))


if __name__ == "__main__":
    main()
