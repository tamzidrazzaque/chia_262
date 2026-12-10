import csv
import hashlib
import io
import json
import tempfile
import time
import unittest
from unittest import mock
from pathlib import Path
from examples.rocket_cost_model.microbench.generic_c_lane_v1 import (
    adapter, cleanup, locked_rootfs_image,
)


class GenericCLaneTests(unittest.TestCase):
    def test_completed_cleanup_request_is_bound_to_exact_generic_image(self):
        plan = {"name": "saturn-generic-c-" + "a" * 24,
                "worker_id": "i-06397d31ea48ce801",
                "identity": {"worker_id": "i-06397d31ea48ce801",
                             "agfi": adapter.AGFI,
                             "driver_sha256": adapter.DRIVER_SHA}}
        image = {"rootfs": "/private/stage/image.img", "rootfs_sha256": "b" * 64}
        request = cleanup.cleanup_request(plan, image)
        self.assertEqual(request["mode"], "remove")
        self.assertEqual(request["root"], "/home/ubuntu/sim_slot_0")
        self.assertTrue(request["allow_modified"])
        self.assertEqual(request["images"], [{
            "name": plan["name"] + "0-image.img", "sha256": "b" * 64}])
        self.assertEqual(request["worker"]["instance"], plan["worker_id"])

    def test_cleanup_stage_allowlist_includes_recorded_prior_descriptors(self):
        workload_id = "integrated-campaign-i009-batch-floating-v1"
        current = "saturn-generic-c-" + "a" * 24
        prior = "saturn-generic-c-" + "b" * 24
        plan = {"name": current, "prior_generated_workloads": [prior],
                "identity": {"workload_id": workload_id}}
        allowed = cleanup._stage_allowlist(plan)
        self.assertIn(current, allowed)
        self.assertIn(prior, allowed)

    def test_completed_cleanup_request_rejects_wrong_target_identity(self):
        plan = {"name": "saturn-generic-c-" + "a" * 24,
                "worker_id": "i-wrong",
                "identity": {"worker_id": "i-other", "agfi": adapter.AGFI,
                             "driver_sha256": adapter.DRIVER_SHA}}
        with self.assertRaises(ValueError):
            cleanup.cleanup_request(plan, {"rootfs": "/private/stage/image.img",
                                            "rootfs_sha256": "b" * 64})

    def test_completed_cleanup_requires_bound_task_completions_and_idle_postflight(self):
        with tempfile.TemporaryDirectory() as directory:
            stage = Path(directory)
            plan = {"image_id": "a" * 64, "worker_id": "i-06397d31ea48ce801"}
            image = {"image_id": plan["image_id"]}
            (stage / "plan.json").write_text(json.dumps(plan))
            (stage / "image-receipt.json").write_text(json.dumps(image))
            plan_hash = adapter.sha256(stage / "plan.json")
            image_hash = adapter.sha256(stage / "image-receipt.json")
            for task in ("infrasetup", "runworkload"):
                record = {"task": task, "image_id": plan["image_id"],
                          "worker_id": plan["worker_id"], "agfi": adapter.AGFI,
                          "driver_sha256": adapter.DRIVER_SHA, "worker_lease_held": True,
                          "plan_sha256": plan_hash, "image_receipt_sha256": image_hash,
                          "returncode": 0}
                (stage / f"{task}.started.json").write_text(json.dumps(record))
                (stage / f"{task}-completion.json").write_text(json.dumps(record))
            postflight = {"worker": {"idle": True, "instance_id": plan["worker_id"],
                                     "agfi": adapter.AGFI,
                                     "driver_sha256": adapter.DRIVER_SHA}}
            (stage / "postflight.json").write_text(json.dumps(postflight))
            cleanup._check_completion(stage, plan, image)
            postflight["worker"]["idle"] = False
            (stage / "postflight.json").write_text(json.dumps(postflight))
            with self.assertRaises(ValueError):
                cleanup._check_completion(stage, plan, image)

    def test_failed_cleanup_requires_hash_bound_fatal_uart_and_exact_run_start(self):
        with tempfile.TemporaryDirectory() as directory:
            stage = Path(directory)
            plan = {"name": "saturn-generic-c-" + "a" * 24,
                    "image_id": "a" * 64, "worker_id": "i-06397d31ea48ce801"}
            image = {}
            (stage / "guest-failure-evidence").mkdir()
            uart = b"Kernel panic - not syncing: Fatal exception\n"
            (stage / "guest-failure-evidence/uartlog").write_bytes(uart)
            (stage / "guest-failure-evidence/failure.json").write_text(json.dumps({
                "job": plan["name"], "diagnostic_stop": False,
                "uart_sha256": hashlib.sha256(uart).hexdigest()}))
            plan_hash = adapter.sha256(stage / "plan.json") if (stage / "plan.json").exists() else "p" * 64
            image_hash = adapter.sha256(stage / "image-receipt.json") if (stage / "image-receipt.json").exists() else "i" * 64
            started = {"task": "runworkload", "image_id": plan["image_id"],
                       "worker_id": plan["worker_id"], "agfi": adapter.AGFI,
                       "driver_sha256": adapter.DRIVER_SHA, "worker_lease_held": True,
                       "plan_sha256": plan_hash, "image_receipt_sha256": image_hash}
            (stage / "plan.json").write_text(json.dumps(plan))
            (stage / "image-receipt.json").write_text(json.dumps(image))
            started["plan_sha256"] = adapter.sha256(stage / "plan.json")
            started["image_receipt_sha256"] = adapter.sha256(stage / "image-receipt.json")
            (stage / "runworkload.started.json").write_text(json.dumps(started))
            accepted = cleanup._check_failed_run(stage, plan, image)
            self.assertEqual(accepted["uart_sha256"], hashlib.sha256(uart).hexdigest())
            (stage / "collection").mkdir()
            (stage / "collection/result.json").write_text(json.dumps({"status": "correct"}))
            with self.assertRaises(ValueError):
                cleanup._check_failed_run(stage, plan, image)

    def test_integrated_campaign_result_key_uses_the_actual_iteration(self):
        self.assertEqual(
            adapter.integrated_campaign_group_key("integrated-campaign-i009-batch-floating-v1"),
            "integrated_campaign_i009_floating")
        self.assertEqual(
            adapter.integrated_campaign_group_key("integrated-campaign-i014-batch-floating-v1"),
            "integrated_campaign_i014_floating")
        with self.assertRaises(ValueError):
            adapter.integrated_campaign_group_key("not-a-campaign")

    def test_integrated_campaign_tsvc_progress_binds_exact_variant_name(self):
        manifest = adapter.fixed_manifest(
            "integrated-campaign-i009-retry-tsvc-s112-v1")
        identity = {"workload_id": manifest["workload_id"], "sample": 2,
                    "nonce": "campaign-marker-test", "progress_interval_seconds": 0}
        lines = [
            "SATURN_GENERIC_C_BEGIN|workload=%s|sample=2|nonce=campaign-marker-test"
            % manifest["workload_id"],
            "SATURN_GENERIC_C_PROBE_PASS|sha=" + "a" * 64,
        ]
        order = manifest["measurement"]["role_order_by_sample"]["2"]
        for name in order:
            variant = manifest["variants"][name]
            lines.append(f"SATURN_ROLE_BEGIN|{name}|elf={variant['elf_sha256']}")
            if variant["kind"] == "tsvc-original":
                for phase in ("main-entry", "init-complete", "kernel-start",
                              "kernel-complete", "oracle-pass", "main-complete"):
                    lines.append(
                        f"TSVC_ORIGINAL_PROGRESS|role={name}|kernel=s112|phase={phase}")
            lines.append(f"SATURN_ROLE_END|{name}|status=0")
        lines.append("SATURN_GENERIC_C_COLLECTION=0")
        parsed = adapter.validate_guest_progress_markers(
            "\n".join(lines), identity, manifest)
        self.assertEqual(set(parsed["roles"]), set(manifest["variants"]))
        wrong = list(lines)
        marker_index = next(i for i, line in enumerate(wrong)
                            if line.startswith("TSVC_ORIGINAL_PROGRESS|role=stock_tsvc_"))
        wrong[marker_index] = wrong[marker_index].replace(
            "role=stock_tsvc_s112_original", "role=stock")
        with self.assertRaises(ValueError):
            adapter.validate_guest_progress_markers("\n".join(wrong), identity, manifest)

    def test_integrated_i010_entry12_candidate_batch_is_profile_bound_and_bounded(self):
        manifest = adapter.validate_manifest(adapter.fixed_manifest(
            "integrated-campaign-i010-entry12-batch-strided-v1"))
        self.assertEqual(manifest["campaign"]["profile_id"],
                         "rocket-saturn-integrated-i010-entry12-load2-store0-v1")
        self.assertEqual(manifest["correctness"]["expected_case_count"], 5)
        self.assertEqual(manifest["campaign"]["profile_sha256"],
                         manifest["source"]["profile_sha256"])
        self.assertEqual(manifest["campaign"]["cases"][0]["id"],
                         "stride176_store_n24")
        self.assertTrue(manifest["campaign"]["cases"][0]["generated_code_changed"])
        self.assertEqual(manifest["variants"]["integrated_strided_entry"]["role"],
                         "integrated")
        for sample in range(5):
            order = manifest["measurement"]["role_order_by_sample"][str(sample)]
            self.assertEqual(set(order), set(manifest["variants"]))
            self.assertEqual(len(order), len(manifest["variants"]))
        runner = adapter._runner({"workload_id": manifest["workload_id"],
                                  "sample": 0, "nonce": "i010-contract-test"})
        self.assertIn("SATURN_GENERIC_C_BEGIN", runner)
        self.assertEqual(runner.count("SATURN_ROLE_BEGIN|"), len(manifest["variants"]))

    def test_integrated_i014_fp_store_candidate_batch_is_profile_bound_and_bounded(self):
        manifest = adapter.validate_manifest(adapter.fixed_manifest(
            "integrated-campaign-i014-batch-floating-v1"))
        self.assertEqual(manifest["campaign"]["profile_id"],
                         "rocket-saturn-integrated-i014-fp8-storebeat2-v1")
        self.assertEqual(manifest["campaign"]["profile_sha256"],
                         manifest["source"]["profile_sha256"])
        self.assertEqual(manifest["correctness"]["expected_case_count"], 4)
        self.assertEqual(manifest["variants"]["integrated_fp32_div_n257"]["role"],
                         "integrated")
        for sample in range(manifest["measurement"]["sample_count"]):
            order = manifest["measurement"]["role_order_by_sample"][str(sample)]
            self.assertEqual(set(order), set(manifest["variants"]))
            self.assertEqual(len(order), len(manifest["variants"]))
        runner = adapter._runner({"workload_id": manifest["workload_id"],
                                  "sample": 0, "nonce": "i014-contract-test"})
        self.assertIn("SATURN_ROLE_BEGIN|stock_fp32_div_n257", runner)
        self.assertEqual(runner.count("SATURN_ROLE_BEGIN|"), len(manifest["variants"]))

    def test_integrated_campaign_contract_is_complete_and_balanced(self):
        manifest = adapter.fixed_manifest("integrated-campaign-i009-22case-v1")
        self.assertEqual(manifest["correctness"]["expected_case_count"], 22)
        self.assertEqual(len(manifest["campaign"]["cases"]), 22)
        self.assertEqual(len(manifest["variants"]), 40)
        for sample in range(5):
            order = manifest["measurement"]["role_order_by_sample"][str(sample)]
            self.assertEqual(len(order), len(manifest["variants"]))
            self.assertEqual(set(order), set(manifest["variants"]))
            for case in manifest["correctness"]["expected_case_ids"]:
                roles = [manifest["variants"][name]["role"] for name in order
                         if case in manifest["variants"][name]["suite_cases"]]
                self.assertEqual(roles, ["stock", "integrated"] if sample % 2 == 0
                                 else ["integrated", "stock"])
        runner = adapter._runner({"workload_id": manifest["workload_id"], "sample": 0})
        self.assertIn("SATURN_ROLE_BEGIN|stock_divrem_n12", runner)
        self.assertIn("SATURN_PROGRESS_DEVICE=/proc/self/fd/2", runner)
        self.assertEqual(runner.count("./program"), 40)

    def test_integrated_campaign_batches_partition_fixed_suite_and_runner_is_bounded(self):
        batch_ids = sorted(name for name in adapter.INTEGRATED_CAMPAIGN_WORKLOADS
                           if name.startswith("integrated-campaign-i009-")
                           and "-batch-" in name)
        self.assertEqual(len(batch_ids), 6)
        all_cases = []
        profile_hashes = set()
        for workload_id in batch_ids:
            manifest = adapter.validate_manifest(adapter.fixed_manifest(workload_id))
            all_cases.extend(manifest["correctness"]["expected_case_ids"])
            profile_hashes.add(manifest["campaign"]["profile_sha256"])
            self.assertEqual(manifest["correctness"]["expected_case_count"],
                             len(manifest["campaign"]["cases"]))
            variant_cases = {case for item in manifest["variants"].values()
                             for case in item["suite_cases"]}
            self.assertEqual(variant_cases,
                             set(manifest["correctness"]["expected_case_ids"]))
            self.assertEqual({name for name, item in manifest["variants"].items()
                              if item["kind"] == "counter-scale"},
                             {"counter_scale_start", "counter_scale_end"})
            for sample in range(manifest["measurement"]["sample_count"]):
                order = manifest["measurement"]["role_order_by_sample"][str(sample)]
                self.assertEqual(len(order), len(manifest["variants"]))
                self.assertEqual(set(order), set(manifest["variants"]))
            runner = adapter._runner({"workload_id": workload_id, "sample": 0,
                                      "nonce": "batch-contract-test"})
            self.assertIn("CAMPAIGN_OUTPUT_BEGIN", runner)
            self.assertIn("CAMPAIGN_OUTPUT_END", runner)
            self.assertIn("while IFS= read -r output_line", runner)
            self.assertNotIn("\nsync\n", runner)
            self.assertEqual(runner.count("SATURN_ROLE_BEGIN|"),
                             len(manifest["variants"]))
            self.assertEqual(runner.count("SATURN_ROLE_END|"),
                             len(manifest["variants"]))
            import subprocess
            parsed = subprocess.run(["bash", "-n"], input=runner, text=True,
                                    capture_output=True)
            self.assertEqual(parsed.returncode, 0, parsed.stderr)
            if "tsvc-" in workload_id:
                self.assertNotRegex(runner, r"\./program[^\n]*2>[^\n]*\.stderr")
        self.assertEqual(len(all_cases), 22)
        self.assertEqual(len(set(all_cases)), 22)
        full = adapter.fixed_manifest("integrated-campaign-i009-22case-v1")
        self.assertEqual(set(all_cases), set(full["correctness"]["expected_case_ids"]))
        self.assertEqual(len(profile_hashes), 1)

    def test_integrated_campaign_s112_retry_is_case_scoped_and_balanced(self):
        retry = adapter.validate_manifest(adapter.fixed_manifest(
            "integrated-campaign-i009-retry-tsvc-s112-v1"))
        original = adapter.fixed_manifest("integrated-campaign-i009-batch-tsvc-a-v1")
        self.assertEqual(retry["campaign"]["profile_sha256"],
                         original["campaign"]["profile_sha256"])
        self.assertEqual(retry["correctness"]["expected_case_ids"],
                         ["tsvc_s112_original"])
        self.assertEqual(set(retry["variants"]), {
            "counter_scale_start", "counter_scale_end",
            "stock_tsvc_s112_original", "integrated_tsvc_s112_original"})
        for sample in range(retry["measurement"]["sample_count"]):
            order = retry["measurement"]["role_order_by_sample"][str(sample)]
            roles = [retry["variants"][name]["role"] for name in order
                     if retry["variants"][name]["kind"] == "tsvc-original"]
            self.assertEqual(roles, ["stock", "integrated"] if sample % 2 == 0
                             else ["integrated", "stock"])
        runner = adapter._runner({"workload_id": retry["workload_id"], "sample": 2})
        self.assertIn("SATURN_ROLE_BEGIN|stock_tsvc_s112_original", runner)
        self.assertNotIn("stock_tsvc_s000_original", runner)
        self.assertNotIn("stock_tsvc_s111_original", runner)

    def test_integrated_campaign_stdout_parsers_reject_mismatches(self):
        manifest = adapter.fixed_manifest("integrated-campaign-i009-22case-v1")
        divrem = manifest["variants"]["stock_divrem_n12"]
        text = ("integer-divrem-cost: pass N=12 checksum=0000000000000001\n"
                "CAMPAIGN_TIMING|family=integer-divrem|n=12|calls=256|cycles=9000|"
                "observable=0000000000000001\n")
        record = adapter._validate_integrated_campaign_stdout(
            text, manifest, "stock_divrem_n12")
        self.assertEqual(record["case_results"][0]["raw_cycles"], 9000)
        with self.assertRaisesRegex(ValueError, "DIV/REM"):
            adapter._validate_integrated_campaign_stdout(text.replace("n=12|calls", "n=24|calls"),
                                                        manifest, "stock_divrem_n12")

        tsvc = manifest["variants"]["stock_tsvc_s2102_original"]
        tsvc_text = ("TSVC_ORIGINAL_RESULT|kernel=s2102|cycles=123|actual_fnv="
                     f"{tsvc['expected_fnv1a64']}|expected_fnv={tsvc['expected_fnv1a64']}|"
                     "mismatches=0\n")
        self.assertTrue(adapter._validate_integrated_campaign_stdout(
            tsvc_text, manifest, "stock_tsvc_s2102_original")["correctness_passed"])

    def test_integrated_campaign_reduction_uses_guest_oracle_tolerance(self):
        manifest = adapter.fixed_manifest("integrated-campaign-i009-batch-tsvc-b-v1")
        text = ("TSVC_ORIGINAL_RESULT|kernel=s31111|cycles=1348054|"
                "actual=0x1.03be64p+2|expected=0x1.03be64p+2|"
                "input_fnv=c93af0ff5bce7db6|mismatches=0\n")
        result = adapter._validate_integrated_campaign_stdout(
            text, manifest, "stock_tsvc_s31111_original")
        self.assertTrue(result["correctness_passed"])
        self.assertEqual(result["case_results"][0]["absolute_error"], 0.0)
        for invalid in (
                text.replace("expected=0x1.03be64p+2", "expected=0x1.03be62p+2"),
                text.replace("actual=0x1.03be64p+2", "actual=0x1.04p+2"),
                text.replace("input_fnv=c93af0ff5bce7db6", "input_fnv=0000000000000000"),
                text.replace("mismatches=0", "mismatches=1")):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                adapter._validate_integrated_campaign_stdout(
                    invalid, manifest, "stock_tsvc_s31111_original")

    def test_integrated_campaign_strided_parser_extracts_fixed_cases(self):
        manifest = adapter.fixed_manifest("integrated-campaign-i009-22case-v1")
        text = ["SATURN_DIRECT_STRIDED_ENTRY_HOLDOUT|phase=main-entry",
                "SATURN_DIRECT_STRIDED_ENTRY_HOLDOUT|case=direct_store_n24|status=pass",
                "SATURN_DIRECT_STRIDED_ENTRY_HOLDOUT|case=direct_store_n48|status=pass",
                "SATURN_DIRECT_STRIDED_ENTRY_HOLDOUT|case=rw176_n24|status=pass",
                "SATURN_DIRECT_STRIDED_ENTRY_HOLDOUT|case=rw176_n48|status=pass",
                "SATURN_DIRECT_STRIDED_ENTRY_HOLDOUT|result=complete|failed_cases=0",
                "# calls=128,trials=5,ordered-fence=iorw",
                "kernel,trial,order,repetitions,raw_cycles,control_cycles,adjusted_cycles,raw_cycles_per_call,control_cycles_per_call,adjusted_cycles_per_call"]
        for trial in range(5):
            for kernel in ("direct_store_n24", "direct_store_n48", "rw176_n24", "rw176_n48"):
                cycles = 128000 + trial
                text.append(f"{kernel},{trial},{trial % 2},128,{cycles},1000,{cycles-1000},"
                            f"{cycles/128:.6f},7.812500,{(cycles-1000)/128:.6f}")
        result = adapter._validate_integrated_campaign_stdout(
            "\n".join(text), manifest, "stock_strided_entry")
        self.assertEqual(result["row_count"], 2)
        self.assertEqual(result["case_results"][0]["raw_cycles"], 128002)
        with self.assertRaisesRegex(ValueError, "row count differs"):
            adapter._validate_integrated_campaign_stdout(
                "\n".join(text[:-1]), manifest, "stock_strided_entry")

    def test_integrated_campaign_counter_scale_gate_is_checked_per_sample(self):
        manifest = adapter.fixed_manifest("integrated-campaign-i009-22case-v1")
        checksums = manifest["measurement"]["counter_scale"]["expected_checksums"]
        text = []
        for n, cycles in zip((262144, 524288, 1048576), (10000, 20000, 40000)):
            text.append(f"CAMPAIGN_COUNTER_SCALE|iters={n}|cycles={cycles}|"
                        f"checksum={checksums[str(n)]}")
        text.append("CAMPAIGN_COUNTER_SCALE_SUMMARY|ratio2=2.000000|ratio4=4.000000|status=pass")
        valid = adapter._validate_integrated_campaign_stdout(
            "\n".join(text), manifest, "counter_scale_start")
        self.assertEqual(valid["counter_scale"]["status"], "pass")
        failed = [line.replace("cycles=20000", "cycles=10000")
                  .replace("cycles=40000", "cycles=10000")
                  for line in text]
        failed[-1] = "CAMPAIGN_COUNTER_SCALE_SUMMARY|ratio2=1.000000|ratio4=1.000000|status=fail"
        result = adapter._validate_integrated_campaign_stdout(
            "\n".join(failed), manifest, "counter_scale_end")
        self.assertEqual(result["counter_scale"]["status"], "fail")
        self.assertFalse(result["timing_valid"])

    def test_locked_rootfs_image_graph_has_only_new_image_write_target(self):
        from pathlib import Path
        root = Path("/tmp/saturn-image-graph-test").resolve()
        base, image = root / "br-base.img", root / "workload.img"
        overlay = root / "overlay"

        def makeImage():
            pass

        def fileDeps():
            pass

        tasks = [
            {"name": str(image), "targets": [image], "file_dep": [base, root / "workload.json"],
             "task_dep": [], "calc_dep": ["calc_s000_dep"],
             "actions": [(makeImage, [])]},
            {"name": "calc_s000_dep", "targets": [], "file_dep": [],
             "task_dep": [], "actions": [(fileDeps, [])]},
            # FireMarshal registers this helper globally, but the image task
            # must not depend on it for a prebuilt accepted base rootfs.
            {"name": "build_busybox", "targets": [root / "busybox"],
             "file_dep": [], "task_dep": [], "actions": []},
        ]
        tasks[1]["actions"] = [(fileDeps, [overlay, None])]
        receipt = locked_rootfs_image.validate_image_graph(tasks, image, base, overlay)
        self.assertTrue(receipt["accepted_base_is_input_only"])
        self.assertFalse(receipt["accepted_base_is_build_target"])
        self.assertEqual(receipt["target_task_dependencies"], [])
        self.assertEqual(receipt["overlay_path"], str(overlay))
        self.assertEqual(receipt["unreferenced_task_names"], ["build_busybox"])

        base_target = [*tasks, {"name": "bad-base", "targets": [base], "actions": []}]
        with self.assertRaisesRegex(ValueError, "base rootfs appears as a build target"):
            locked_rootfs_image.validate_image_graph(base_target, image, base, overlay)
        dependent = [dict(tasks[0], task_dep=["build_busybox"]), *tasks[1:]]
        with self.assertRaisesRegex(ValueError, "depends on a build task"):
            locked_rootfs_image.validate_image_graph(dependent, image, base, overlay)
        bad_overlay = [dict(tasks[0]), dict(tasks[1]), dict(tasks[2])]
        bad_overlay[1]["actions"] = [(fileDeps, [root / "other-overlay", None])]
        with self.assertRaisesRegex(ValueError, "exact staged overlay"):
            locked_rootfs_image.validate_image_graph(bad_overlay, image, base, overlay)

    def test_locked_rootfs_builder_uses_and_pins_firemarshal_from_base_path(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            chipyard = root / "pinned-chipyard"
            firemarshal = root / "software/firemarshal"
            (firemarshal / "images/firechip/br-base").mkdir(parents=True)
            (firemarshal / "marshal").write_text("#!/bin/sh\n")
            base = firemarshal / "images/firechip/br-base/br-base.img"
            base.write_bytes(b"locked base")
            commit = "a" * 40
            with mock.patch.object(
                    locked_rootfs_image.subprocess, "check_output",
                    side_effect=[commit + "\n", commit + "\n"]) as check:
                resolved, actual = locked_rootfs_image.resolve_pinned_firemarshal(
                    chipyard, base)
            self.assertEqual(resolved, firemarshal.resolve())
            self.assertEqual(actual, commit)
            self.assertEqual(check.call_args_list[0].args[0][-1],
                             "HEAD:software/firemarshal")

            with mock.patch.object(
                    locked_rootfs_image.subprocess, "check_output",
                    side_effect=[commit + "\n", "b" * 40 + "\n"]), \
                 self.assertRaisesRegex(ValueError, "differs from pinned Chipyard gitlink"):
                locked_rootfs_image.resolve_pinned_firemarshal(chipyard, base)

    def test_locked_rootfs_config_strips_inherited_base_build_inputs(self):
        from types import SimpleNamespace
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            base = root / "base.img"
            base.write_bytes(b"accepted rootfs")
            config = {
                "name": "saturn-generic-c-" + "a" * 24,
                "base": "br-base.json",
                "runSpec": SimpleNamespace(command="sh /root/saturn-generic-c/run.sh",
                                            path=None),
                "builder": object(),
                "overlay": root / "overlay",
                "files": ["inherited trigger files"],
                "host-init": "inherited host script",
                "linux": {"source": "inherited kernel"},
                "firmware": {"source": "inherited firmware"},
                "base-deps": ["protected base task"],
                "out-dir": root / "ignored-out-dir",
                "img-sz": 1024,
                "cfg-file": root / "workload.json",
                "workdir": root,
                "use-parent-bin": True,
                "nodisk": False,
            }
            expected = root / "private-images"
            result = locked_rootfs_image.configure_leaf_image(
                config, config["name"], base, expected)
            self.assertEqual(result, expected / config["name"] / (config["name"] + ".img"))
            self.assertEqual(config["base-img"], base)
            self.assertEqual(config["base-deps"], [])
            self.assertFalse(config["use-parent-bin"])
            for key in ("files", "host-init", "linux", "firmware", "base"):
                self.assertNotIn(key, config)
            self.assertIsNotNone(config["builder"])

            config["base"] = "br-base.json"
            config["runSpec"] = SimpleNamespace(command="false", path=None)
            with self.assertRaisesRegex(ValueError, "guest command differs"):
                locked_rootfs_image.configure_leaf_image(
                    config, config["name"], base, expected)

    def test_locked_rootfs_image_mode_rejects_non_original_tsvc(self):
        manifest = adapter.fixed_manifest("memory-stride176-cycle-v1")
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            bundle = root / "bundle"
            bundle.mkdir()
            (bundle / "manifest.json").write_text(json.dumps(manifest))
            with mock.patch.object(adapter, "verify_bundle", return_value={}), \
                 self.assertRaisesRegex(ValueError, "restricted to fixed admitted overlay workloads"):
                adapter.stage(bundle, root / "platform.json", root / "stage",
                              image_build_mode=locked_rootfs_image.MODE)

    def test_portable_s000_locked_rootfs_stage_binds_mode_and_builder(self):
        self._assert_locked_rootfs_stage(
            "tsvc-original-s000-v1")

    def test_portable_s111_locked_rootfs_stage_binds_mode_and_builder(self):
        self._assert_locked_rootfs_stage(
            "tsvc-original-s111-v1")

    def test_portable_s112_locked_rootfs_stage_binds_mode_and_builder(self):
        self._assert_locked_rootfs_stage(
            "tsvc-original-s112-v1")

    def test_portable_s122_locked_rootfs_stage_binds_mode_and_builder(self):
        self._assert_locked_rootfs_stage(
            "tsvc-original-s122-v1")

    def test_portable_s31111_locked_rootfs_stage_binds_mode_and_builder(self):
        self._assert_locked_rootfs_stage(
            "tsvc-original-s31111-v1")
        self.assertIn("tsvc-original-s31111-v1", adapter.LOCKED_ROOTFS_TSVC_WORKLOADS)

    def test_locked_rootfs_overlay_allowlist_is_exact(self):
        self.assertIn("direct-strided-shorttrip-request-v1", adapter.LOCKED_ROOTFS_OVERLAY_WORKLOADS)
        self.assertIn("integer-divrem-element4-n12-v1", adapter.LOCKED_ROOTFS_OVERLAY_WORKLOADS)
        manifest = adapter.fixed_manifest(
            "integer-divrem-stock-numerical-integrated-v2-n12-v1")
        self.assertEqual(
            set(manifest["variants"]),
            {"stock", "numerical_only_28", "saturn_parent", "integrated_v2"})
        self.assertIn(manifest["workload_id"], adapter.DIVREM_BALANCED_ROLE_WORKLOADS)
        self.assertIn(manifest["workload_id"], adapter.DIVREM_SOURCE_BOUND_WORKLOADS)
        self.assertIn(manifest["workload_id"], adapter.LOCKED_ROOTFS_OVERLAY_WORKLOADS)
        self.assertEqual(
            manifest["measurement"]["role_order_by_sample"]["2"],
            ["integrated_v2", "saturn_parent", "numerical_only_28", "stock"])
        capture = adapter.fixed_manifest(
            "integer-divrem-stock-numerical-integrated-v2-n12-capture-v1")
        self.assertEqual(adapter.validate_manifest(capture), capture)
        self.assertIn(capture["workload_id"], adapter.LOCKED_ROOTFS_OVERLAY_WORKLOADS)
        self.assertIn(capture["workload_id"], adapter.DIVREM_BALANCED_ROLE_WORKLOADS)
        self.assertEqual(
            capture["measurement"]["role_order_by_sample"]["3"],
            ["integrated_v2", "saturn_parent", "numerical_only_28", "stock"])
        runner = adapter._runner({"workload_id": capture["workload_id"],
                                  "sample": 3, "nonce": "capture-test"})
        for role in capture["variants"]:
            stdout = f"cat /root/saturn-generic-c/result/variants/{role}.stdout"
            stderr = f"cat /root/saturn-generic-c/result/variants/{role}.stderr"
            begin = runner.index(f"SATURN_ROLE_BEGIN|{role}|")
            end = runner.index(f"SATURN_ROLE_END|{role}|", begin)
            self.assertLess(runner.index(stdout, begin), end)
            self.assertLess(runner.index(stderr, begin), end)
        syntax = adapter.subprocess.run(["sh", "-n"], input=runner, text=True,
                                        capture_output=True, check=False)
        self.assertEqual(syntax.returncode, 0, syntax.stderr)
        poster = adapter.fixed_manifest(
            "integer-divrem-stock-numerical-integrated-v2-n12-poster-v1")
        self.assertEqual(adapter.validate_manifest(poster), poster)
        self.assertEqual(set(poster["variants"]),
                         {"stock", "numerical_only_28", "integrated_v2"})
        self.assertIn(poster["workload_id"], adapter.DIVREM_SOURCE_BOUND_WORKLOADS)
        self.assertIn(poster["workload_id"], adapter.LOCKED_ROOTFS_OVERLAY_WORKLOADS)
        self.assertEqual(poster["measurement"]["role_order_by_sample"]["1"],
                         ["stock", "integrated_v2", "numerical_only_28"])
        poster_runner = adapter._runner({"workload_id": poster["workload_id"],
                                         "sample": 1, "nonce": "poster-test"})
        positions = [poster_runner.index(f"SATURN_ROLE_BEGIN|{name}|")
                     for name in poster["measurement"]["role_order_by_sample"]["1"]]
        self.assertEqual(positions, sorted(positions))
        for role in poster["measurement"]["role_order_by_sample"]["1"]:
            begin = poster_runner.index(f"SATURN_ROLE_BEGIN|{role}|")
            end = poster_runner.index(f"SATURN_ROLE_END|{role}|", begin)
            self.assertLess(
                poster_runner.index(
                    f"cat /root/saturn-generic-c/result/variants/{role}.stdout", begin), end)
            self.assertLess(
                poster_runner.index(
                    f"cat /root/saturn-generic-c/result/variants/{role}.stderr", begin), end)
        poster_repeat = adapter.fixed_manifest(
            "integer-divrem-stock-numerical-integrated-v2-n12-poster-v2")
        self.assertEqual(adapter.validate_manifest(poster_repeat), poster_repeat)
        self.assertIn(poster_repeat["workload_id"], adapter.DIVREM_BALANCED_ROLE_WORKLOADS)
        self.assertIn(poster_repeat["workload_id"], adapter.DIVREM_SOURCE_BOUND_WORKLOADS)
        self.assertIn(poster_repeat["workload_id"], adapter.LOCKED_ROOTFS_OVERLAY_WORKLOADS)
        repeat_order = poster_repeat["measurement"]["role_order_by_sample"]["2"]
        self.assertEqual(repeat_order,
                         ["numerical_only_28", "integrated_v2", "stock"])
        repeat_runner = adapter._runner({"workload_id": poster_repeat["workload_id"],
                                         "sample": 2, "nonce": "poster-repeat-test"})
        repeat_positions = [repeat_runner.index(f"SATURN_ROLE_BEGIN|{name}|")
                            for name in repeat_order]
        self.assertEqual(repeat_positions, sorted(repeat_positions))
        self.assertNotIn("memory-stride176-cycle-v1", adapter.LOCKED_ROOTFS_OVERLAY_WORKLOADS)

    def test_shorttrip_request_locked_rootfs_stage_binds_builder_and_base(self):
        self._assert_locked_rootfs_stage(
            "direct-strided-shorttrip-request-v1")

    def test_portable_tsvc_batch_locked_rootfs_stage_binds_mode_and_builder(self):
        self._assert_locked_rootfs_stage(
            "tsvc-original-portable-batch-v1")

    def test_portable_tsvc_batch_v2_adds_only_fixed_s122_roles(self):
        manifest = adapter.fixed_manifest("tsvc-original-portable-batch-v2")
        self.assertEqual(adapter.validate_manifest(manifest), manifest)
        self.assertEqual(len(manifest["variants"]), 10)
        self.assertEqual(manifest["correctness"]["role_sets"]["s122"],
                         ["scalar", "stock", "saturn"])
        self.assertEqual(manifest["correctness"]["full_array_fnv1a64_by_kernel"]["s122"],
                         "b0d10c9641df0f09")
        self.assertEqual(manifest["progress"]["device"], "/proc/self/fd/2")
        self.assertIn("s122 writes directly to STDERR_FILENO",
                      manifest["progress"]["mechanism"])
        contract = manifest["source"]["source_contracts"]["s122"]
        self.assertEqual(adapter.sha256(adapter.MANIFEST_PATHS["tsvc-original-s122-v1"]),
                         contract["original_contract_sha256"])
        source_dir = (adapter.HERE.parents[3] / "examples/rocket_cost_model/microbench"
                      / "compiler_kernels_c/tsvc_original_s122_v1")
        for field, filename in contract["source"]["source_files"].items():
            self.assertEqual(adapter.sha256(source_dir / filename),
                             contract["source"]["source_sha256"][field])
        runner = adapter._runner({"workload_id": manifest["workload_id"],
                                  "sample": 1, "nonce": "portable-batch-v2"})
        result = adapter.subprocess.run(["sh", "-n"], input=runner, text=True,
                                        capture_output=True, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("programs/s122/scalar/program", runner)
        self.assertIn("programs/s122/stock/program", runner)
        self.assertIn("programs/s122/saturn/program", runner)
        self.assertIn("SATURN_PROGRESS_CHANNEL|configured=/proc/self/fd/2", runner)

        with tempfile.TemporaryDirectory() as temp:
            guest = Path(temp)
            (guest / "variants").mkdir()
            identity = {"workload_id": manifest["workload_id"], "sample": 1,
                        "nonce": "portable-batch-v2", "progress_interval_seconds": 0}
            (guest / "identity.json").write_text(json.dumps(identity))
            (guest / "job.status").write_text("0\n")
            (guest / "collection.status").write_text("0\n")
            (guest / "probe.sha256").write_text("a" * 64 + "  /root/rvv-probe\n")
            (guest / "probe.txt").write_text("RVV_GATE_PASS\n")
            (guest / "cpuinfo.txt").write_text("processor : 0\nisa : rv64imafdcv\n")
            (guest / "uname.txt").write_text("Linux test\n")
            markers = [
                f"SATURN_GENERIC_C_BEGIN|workload={identity['workload_id']}|"
                f"sample=1|nonce={identity['nonce']}",
                "SATURN_GENERIC_C_PROBE_PASS|sha=" + "a" * 64,
            ]
            for name, variant in manifest["variants"].items():
                kernel = variant["kernel"]
                oracle = manifest["correctness"]["full_array_fnv1a64_by_kernel"][kernel]
                output = (f"TSVC_ORIGINAL_RESULT|kernel={kernel}|cycles=12345"
                          f"|actual_fnv={oracle}|expected_fnv={oracle}|mismatches=0\n")
                (guest / "variants" / f"{name}.status").write_text("0\n")
                (guest / "variants" / f"{name}.elf.sha256").write_text(
                    variant["elf_sha256"] + "  program\n")
                (guest / "variants" / f"{name}.stdout").write_text(output)
                markers.append(f"SATURN_ROLE_BEGIN|{name}|elf={variant['elf_sha256']}")
                markers.extend(
                    f"TSVC_ORIGINAL_PROGRESS|role={variant['role']}|kernel={kernel}|phase={phase}"
                    for phase in manifest["progress"]["per_variant_phases"])
                markers.append(f"SATURN_ROLE_END|{name}|status=0")
            markers.append("SATURN_GENERIC_C_COLLECTION=0")
            adapter.validate_guest_progress_markers("\n".join(markers), identity, manifest)
            result = adapter.validate_guest_result(guest, identity)
            self.assertEqual(set(result["comparison_groups"]), {"s000", "s111", "s112", "s122"})
            self.assertTrue(all(not group["timing_valid"]
                                for group in result["comparison_groups"].values()))

    def test_s122_mismatch_reporter_is_separate_from_frozen_v1_source(self):
        import json
        manifest = adapter.fixed_manifest("tsvc-original-s122-mismatch-detail-v1")
        self.assertEqual(adapter.validate_manifest(manifest), manifest)
        self.assertIn(manifest["workload_id"], adapter.ORIGINAL_PORTABLE_TSVC_WORKLOADS)
        self.assertIn(manifest["workload_id"], adapter.LOCKED_ROOTFS_TSVC_WORKLOADS)
        self.assertEqual(manifest["source"]["source_files"]["driver"],
                         "driver_mismatch_detail.c")
        report_path = (adapter.HERE.parents[3] / "examples/rocket_cost_model/hardware_review"
                       / "tsvc-rvv-pilot/s122-mismatch-detail-local-20261207.json")
        report = json.loads(report_path.read_text())
        source_dir = (adapter.HERE.parents[3] / "examples/rocket_cost_model/microbench"
                      / "compiler_kernels_c/tsvc_original_s122_v1")
        self.assertEqual(
            adapter.sha256(source_dir / "driver.c"),
            report["change"]["fixed_v1_driver_sha256"])
        self.assertEqual(
            adapter.sha256(source_dir / "driver_mismatch_detail.c"),
            report["change"]["source_sha256"])
        self.assertEqual(
            adapter.sha256(source_dir / "build_mismatch_detail_roles.sh"),
            report["build"]["script_sha256"])

    def _assert_locked_rootfs_stage(self, workload_id):
        import yaml
        manifest = adapter.fixed_manifest(workload_id)
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            bundle = root / "bundle"
            (bundle / "programs").mkdir(parents=True)
            (bundle / "manifest.json").write_text(json.dumps(manifest))
            for variant in manifest["variants"].values():
                program = bundle / variant["path"]
                program.parent.mkdir(parents=True, exist_ok=True)
                program.write_bytes(b"ELF test payload")
            chipyard, chia = root / "chipyard", root / "chia_262"
            runtime_policy = chia / "chia/firesim/runtime_policy.py"
            runtime_policy.parent.mkdir(parents=True)
            runtime_policy.write_text("# policy\n")
            runtime = root / "runtime.yaml"
            runtime.write_text(yaml.safe_dump({"run_farm": {}, "metasimulation": {},
                                               "target_config": {}, "workload": {}}))
            boot, rootfs, probe = root / "boot.bin", root / "br-base.img", root / "probe"
            bundle_tar, manager_adapter = root / "driver.tar", root / "manager.py"
            boot.write_bytes(b"accepted boot")
            rootfs.write_bytes(b"accepted rootfs")
            probe.write_bytes(b"RVV probe")
            bundle_tar.write_bytes(b"driver bundle")
            manager_adapter.write_text(
                "'config_runtime_saturn_gate.yaml'\n'config_hwdb.yaml'\n"
                'FIRESIM_DIR = "/home/ray/firesim"\n'
                'DEPLOY_DIR = f"{FIRESIM_DIR}/deploy"\n'
                "system_known_hosts='/home/ubuntu/.ssh/known_hosts'\n")
            site = {"worker_id": "i-06397d31ea48ce801", "chipyard_root": str(chipyard),
                    "worker_ip": "192.0.2.10", "known_hosts": str(root / "known_hosts"),
                    "artifacts": {
                        "driver": {"sha256": adapter.DRIVER_SHA},
                        "base_rootfs": {"path": str(rootfs),
                                        "sha256": adapter.sha256(rootfs)},
                        "base_bootbinary": {"path": str(boot),
                                             "sha256": adapter.sha256(boot)},
                        "runtime_template": {"path": str(runtime)},
                        "rvv_probe": {"path": str(probe)},
                        "driver_bundle": {"path": str(bundle_tar)},
                        "native_manager_adapter": {"path": str(manager_adapter)}}}
            platform_path = root / "platform.json"
            platform_path.write_text("{}\n")
            receipt = {"schema": "saturn-generic-c-intake-v1",
                       "workload_id": manifest["workload_id"],
                       "manifest_sha256": adapter.sha256(bundle / "manifest.json"),
                       "elf_sha256": {key: value["elf_sha256"]
                                      for key, value in manifest["variants"].items()}}
            with mock.patch.object(adapter, "verify_bundle", return_value=receipt), \
                 mock.patch.object(adapter, "verify_platform", return_value=site):
                plan = adapter.stage(bundle, platform_path, root / "stage",
                                     image_build_mode=locked_rootfs_image.MODE)
                self.assertEqual(adapter.verify_stage(root / "stage"), plan)
                self.assertEqual(plan["identity"]["image_build_mode"],
                                 locked_rootfs_image.MODE)
                self.assertEqual(plan["image_builder_sha256"],
                                 adapter.sha256(adapter.HERE / "locked_rootfs_image.py"))
                self.assertEqual(plan["locked_base_rootfs_sha256"],
                                 adapter.sha256(rootfs))
                changed = dict(plan)
                changed["image_builder_sha256"] = "0" * 64
                (root / "stage/plan.json").write_text(json.dumps(changed, indent=2) + "\n")
                with self.assertRaisesRegex(ValueError, "builder or accepted base identity"):
                    adapter.verify_stage(root / "stage")

    def test_native_manager_firesim_root_binding_is_exact_and_fail_closed(self):
        source = ('FIRESIM_DIR = "/home/ray/firesim"\n'
                  'DEPLOY_DIR = f"{FIRESIM_DIR}/deploy"\n')
        bound = adapter.bind_native_manager_firesim_root(
            source, "/pinned/chipyard/sims/firesim")
        self.assertIn('FIRESIM_DIR = \'/pinned/chipyard/sims/firesim\'', bound)
        self.assertIn('DEPLOY_DIR = f"{FIRESIM_DIR}/deploy"', bound)
        for unexpected in (source.replace("/home/ray/firesim", "/other/root"),
                           source + 'FIRESIM_DIR = "/home/ray/firesim"\n',
                           source.replace('DEPLOY_DIR = f"{FIRESIM_DIR}/deploy"', "")):
            with self.assertRaisesRegex(ValueError, "FireSim root layout changed"):
                adapter.bind_native_manager_firesim_root(
                    unexpected, "/pinned/chipyard/sims/firesim")

    def test_native_manager_deploy_path_binding_is_exact_and_fail_closed(self):
        source = ("from pathlib import Path\n"
                  "root=Path('/source/chipyard/sims/firesim/deploy')\n"
                  "os.chdir(root)\n"
                  "sys.path.insert(0,str(root))\n"
                  "runpy.run_path(str(root/'firesim'),run_name='__main__')\n")
        bound = adapter.bind_native_manager_firesim_root(
            source, "/pinned/chipyard/sims/firesim")
        self.assertIn("root = Path('/pinned/chipyard/sims/firesim') / 'deploy'", bound)
        self.assertIn("os.chdir(root)", bound)
        self.assertIn("sys.path.insert(0,str(root))", bound)
        self.assertIn("root/'firesim'", bound)
        for unexpected in (
                source.replace("/source/chipyard/sims/firesim/deploy", "/other/deploy"),
                source + "root = Path('/duplicate/sims/firesim/deploy')\n",
                source.replace("root=Path(", "root = resolve(Path(")):
            with self.assertRaisesRegex(ValueError, "FireSim root layout changed"):
                adapter.bind_native_manager_firesim_root(
                    unexpected, "/pinned/chipyard/sims/firesim")

    def test_tsvc_retry_allowlist_is_exact_and_bounded(self):
        prior = adapter.TSVC_RETRY_PRIOR_STAGE_IDS
        active = adapter.TSVC_ACTIVE_STAGE_IDS
        self.assertIn("saturn-generic-c-5db4ccb17fb7056291628f8c", prior)
        self.assertIn("saturn-generic-c-e17cd238679d890cb1772dae", prior)
        current = "saturn-generic-c-" + "f" * 24
        self.assertEqual(
            adapter.stage_workload_allowlist("tsvc-s116-cycle-v1", current),
            [adapter.RETAINED_GENERIC_WORKLOAD,
             *adapter.RETAINED_CONSUMED_GENERIC_STAGE_IDS, *prior, *active, current])
        self.assertEqual(
            adapter.stage_workload_allowlist("memory-stride176-cycle-v1"),
            [adapter.RETAINED_GENERIC_WORKLOAD,
             *adapter.RETAINED_CONSUMED_GENERIC_STAGE_IDS, *prior, *active])
        audited = "saturn-generic-c-683a95e0f51db9a83506d48e"
        self.assertEqual(
            adapter.stage_workload_allowlist("integrated-campaign-i009-batch-divrem-v1",
                                             prior_names=(audited,)),
            [adapter.RETAINED_GENERIC_WORKLOAD,
             *adapter.RETAINED_CONSUMED_GENERIC_STAGE_IDS, *prior, audited, *active])
        with self.assertRaisesRegex(ValueError, "prior generated workload IDs"):
            adapter.stage_workload_allowlist("integrated-campaign-i009-batch-divrem-v1",
                                             prior_names=("saturn-generic-c-unreviewed",))
        with self.assertRaisesRegex(ValueError, "canonical generic workload"):
            adapter.stage_workload_allowlist("tsvc-s116-cycle-v1", "saturn-generic-c-anything")
        with self.assertRaisesRegex(ValueError, "not admitted"):
            adapter.stage_workload_allowlist("saturn-generic-c-unreviewed")

    def test_consumed_divrem_stage_is_retained_only_for_source_status(self):
        from examples.rocket_cost_model.saturn_spec.platform import validate_source_status
        consumed = "saturn-generic-c-9741dba80fa4fdfcdbbeca50"
        failed_collection = "saturn-generic-c-10e11d2a933dcdfe8bb10023"
        completed = "saturn-generic-c-b9264b47f13dd6f61a9f8f00"
        panic = "saturn-generic-c-8683e46b79d8082b76edc1a6"
        divrem_v2 = "saturn-generic-c-807dc455f3013da5f0877579"
        element4_n12_completed = "saturn-generic-c-3817dd1ec5158c3016317d41"
        element3_n12_worker2_panic = "saturn-generic-c-332087bc2647b9585a30125f"
        tracerv_smoke = "saturn-generic-c-2b6e21c4a28fc84a30102c2d"
        s114_timeout = "saturn-generic-c-8ae1b947693c86065abfa095"
        s2102_timeout = "saturn-generic-c-cbac8d4ce38bf3c276b99b37"
        s114_progress_diagnostic = "saturn-generic-c-b0f208cc2b9e89ec78df5576"
        reduction_repeat = "saturn-generic-c-8bebdfa8a26d4a169c4bbf9a"
        direct_strided_boot_panic = "saturn-generic-c-ea03ea63c82b9723586aa870"
        reduction_panic = "saturn-generic-c-78857345b9dcec862744ebfc"
        reduction_completed = "saturn-generic-c-fa4f492a78432a418de70fbb"
        direct_strided_worker1 = "saturn-generic-c-cbc7f977ff2ccc75dbc92a13"
        direct_strided_worker2 = "saturn-generic-c-85dae049f225a52b9dcecee5"
        shorttrip_completed = "saturn-generic-c-192445009803306214fd17c0"
        portable_s111_panic = "saturn-generic-c-50f57e52e6c356ef50169011"
        portable_s000_panic = "saturn-generic-c-328bd805f400015874d70df9"
        portable_s000_superseded = "saturn-generic-c-fb999621d8aa9d2274091116"
        tsvc_batch_timeout = "saturn-generic-c-97ca2750939a0941f9927508"
        strided_interaction_sample000 = "saturn-generic-c-229568f6622a4b02b1c59071"
        strided_interaction_sample001 = "saturn-generic-c-5aabf46554292954ab51f82c"
        admitted = adapter.stage_workload_allowlist(
            "integer-divrem-cost-sensitivity-v1")
        self.assertIn(consumed, adapter.RETAINED_CONSUMED_GENERIC_STAGE_IDS)
        self.assertIn(failed_collection, adapter.RETAINED_CONSUMED_GENERIC_STAGE_IDS)

        self.assertIn(completed, adapter.RETAINED_CONSUMED_GENERIC_STAGE_IDS)
        self.assertIn(panic, adapter.RETAINED_CONSUMED_GENERIC_STAGE_IDS)
        self.assertIn(divrem_v2, adapter.RETAINED_CONSUMED_GENERIC_STAGE_IDS)
        self.assertIn(element4_n12_completed, adapter.RETAINED_CONSUMED_GENERIC_STAGE_IDS)
        self.assertIn(element3_n12_worker2_panic, adapter.RETAINED_CONSUMED_GENERIC_STAGE_IDS)
        self.assertIn(tracerv_smoke, adapter.RETAINED_CONSUMED_GENERIC_STAGE_IDS)
        self.assertIn(s114_timeout, adapter.RETAINED_CONSUMED_GENERIC_STAGE_IDS)
        self.assertIn(s2102_timeout, adapter.RETAINED_CONSUMED_GENERIC_STAGE_IDS)
        self.assertIn(s114_progress_diagnostic, adapter.RETAINED_CONSUMED_GENERIC_STAGE_IDS)
        self.assertIn(reduction_repeat, adapter.RETAINED_CONSUMED_GENERIC_STAGE_IDS)
        self.assertIn(direct_strided_boot_panic, adapter.RETAINED_CONSUMED_GENERIC_STAGE_IDS)
        self.assertIn(reduction_panic, adapter.RETAINED_CONSUMED_GENERIC_STAGE_IDS)
        self.assertIn(reduction_completed, adapter.RETAINED_CONSUMED_GENERIC_STAGE_IDS)
        self.assertIn(direct_strided_worker1, adapter.RETAINED_CONSUMED_GENERIC_STAGE_IDS)
        self.assertIn(direct_strided_worker2, adapter.RETAINED_CONSUMED_GENERIC_STAGE_IDS)
        self.assertIn(shorttrip_completed, adapter.RETAINED_CONSUMED_GENERIC_STAGE_IDS)
        self.assertIn(portable_s111_panic, adapter.RETAINED_CONSUMED_GENERIC_STAGE_IDS)
        self.assertIn(portable_s000_panic, adapter.RETAINED_CONSUMED_GENERIC_STAGE_IDS)
        self.assertIn(portable_s000_superseded, adapter.RETAINED_CONSUMED_GENERIC_STAGE_IDS)
        self.assertIn(tsvc_batch_timeout, adapter.RETAINED_CONSUMED_GENERIC_STAGE_IDS)
        self.assertIn(strided_interaction_sample000,
                      adapter.RETAINED_CONSUMED_GENERIC_STAGE_IDS)
        self.assertIn(strided_interaction_sample001,
                      adapter.RETAINED_CONSUMED_GENERIC_STAGE_IDS)
        self.assertIn(consumed, admitted)
        self.assertIn(failed_collection, admitted)
        self.assertIn(completed, admitted)
        self.assertIn(panic, admitted)
        self.assertIn(divrem_v2, admitted)
        self.assertIn(element4_n12_completed, admitted)
        self.assertIn(element3_n12_worker2_panic, admitted)
        self.assertIn(tracerv_smoke, admitted)
        self.assertIn(s114_timeout, admitted)
        self.assertIn(s2102_timeout, admitted)
        self.assertIn(s114_progress_diagnostic, admitted)
        self.assertIn(reduction_repeat, admitted)
        self.assertIn(direct_strided_boot_panic, admitted)
        self.assertIn(portable_s111_panic, admitted)
        self.assertIn(portable_s000_panic, admitted)
        self.assertIn(tsvc_batch_timeout, admitted)
        for retained in adapter.RETAINED_CONSUMED_GENERIC_STAGE_IDS:
            validate_source_status(
                "?? deploy/workloads/" + retained + ".json\n"
                "?? deploy/workloads/" + retained + "/README\n",
                "sims/firesim", allowed_workload=admitted)
            with self.assertRaisesRegex(ValueError, "source pin/status"):
                validate_source_status(
                    "?? deploy/workloads/" + retained + "/unexpected.py\n",
                    "sims/firesim", allowed_workload=admitted)
        with self.assertRaisesRegex(ValueError, "source pin/status"):
            validate_source_status(
                "?? deploy/workloads/" + consumed + "/unexpected.py\n",
                "sims/firesim", allowed_workload=admitted)
        with self.assertRaisesRegex(ValueError, "source pin/status"):
            validate_source_status(
                "?? deploy/workloads/saturn-generic-c-" + "0" * 24 + ".json\n",
                "sims/firesim", allowed_workload=admitted)

    def test_verified_historical_stage_ids_are_narrow_source_status_retention(self):
        known = {
            "saturn-generic-c-61be19f05b8e392806833173",  # original TSVC s000 infrasetup stopped
            "saturn-generic-c-41c2bd930941bbe1db87e39f",  # VLS pre-workload panic
            "saturn-generic-c-cebc5beb6320ca6aaa1a6547",  # completed DIV/REM sample
            "saturn-generic-c-1e3c71426ec7ae615d12a399",  # completed direct-entry sample
            "saturn-generic-c-ff55ae150604d05b44131a90",  # completed s114 tail v2
            "saturn-generic-c-aa53f0081401062ec37b07bd",  # direct-entry boot panic
            "saturn-generic-c-22b649a939e797a150548900",  # s114 oracle failure
            "saturn-generic-c-192445009803306214fd17c0",  # completed short-trip request pilot
            "saturn-generic-c-cc26638b9c5e3cadf01ed4ad",  # s114 explicit correctness diagnostic
            "saturn-generic-c-10af739a1d5cf74fe2bdc868",  # DIV/REM v2 worker2 sample002
            "saturn-generic-c-938d98e82ad7b6d4016a3ffd",  # superseded s114 direct-strided stage
            "saturn-generic-c-8a5d13f1a35ed1177e8ece7f",  # completed entry16 sample000
            "saturn-generic-c-158f9a1c962acc63a048b18e",  # staged entry16 sample001, never dispatched
            "saturn-generic-c-fd9d4e093c51ecdefe1fe0b8",  # completed original portable s000 diagnostic
            "saturn-generic-c-50f57e52e6c356ef50169011",  # original portable s111 Linux panic
            "saturn-generic-c-328bd805f400015874d70df9",  # original portable s000 Linux panic
            "saturn-generic-c-abd1901bcbce33e380de25b0",  # original portable s112 Linux panic
            "saturn-generic-c-55bb08e39f19c3913e4026bc",  # original portable s122 correctness failure
            "saturn-generic-c-36f42ec01f3d221a532cf5c5",  # completed DIV/REM element4 N12 worker2 sample002
            "saturn-generic-c-bc15e6850c96acd76480ccf6",  # s122 worker1 sample003 pre-workload panic
            "saturn-generic-c-4106e61a876b4a8b21dba40c",  # completed s2102 request0 pilot, consumed
            "saturn-generic-c-1a8e9dfdc796caba512ccdfe",  # completed reverse-order s2102 repeat
            "saturn-generic-c-cf3ebfc39727e1b7ccfa30a5",  # completed earlier s2102 request0 sample
            "saturn-generic-c-4abc1958135733625a8da552",  # completed integrated V1 N12 stock comparison
            "saturn-generic-c-6edd86b270806240fb4ea096",  # worker2 N12 sample002 stopped for low free space before workload launch
            "saturn-generic-c-25ea125514060d5385dd99b7",  # completed poster N12 sample002 on worker1
        }
        self.assertTrue(known.issubset(set(adapter.RETAINED_CONSUMED_GENERIC_STAGE_IDS)))
        current = "saturn-generic-c-" + "a" * 24
        admitted = set(adapter.stage_workload_allowlist("s114-bounded-cycle-v1", current))
        self.assertTrue(known.issubset(admitted))
        self.assertNotIn("saturn-generic-c-" + "b" * 24, admitted)

    def test_completed_s2102_store_request_stage_is_retained_only_for_source_audit(self):
        from examples.rocket_cost_model.saturn_spec.platform import validate_source_status

        completed = "saturn-generic-c-4106e61a876b4a8b21dba40c"
        allowed = adapter.stage_workload_allowlist("tsvc-original-s2102-v1")
        self.assertIn(completed, allowed)
        validate_source_status(
            "?? deploy/workloads/" + completed + ".json\n"
            "?? deploy/workloads/" + completed + "/README\n",
            "sims/firesim", allowed)
        with self.assertRaisesRegex(ValueError, "source pin/status changed"):
            validate_source_status(
                "?? deploy/workloads/saturn-generic-c-4106e61a876b4a8b21dba40d.json\n",
                "sims/firesim", allowed)

    def test_completed_s2102_reverse_stage_is_retained_only_for_source_audit(self):
        from examples.rocket_cost_model.saturn_spec.platform import validate_source_status

        completed = "saturn-generic-c-1a8e9dfdc796caba512ccdfe"
        allowed = adapter.stage_workload_allowlist("tsvc-original-s2102-scale-v1")
        self.assertIn(completed, allowed)
        validate_source_status(
            "?? deploy/workloads/" + completed + ".json\n"
            "?? deploy/workloads/" + completed + "/README\n",
            "sims/firesim", allowed)
        with self.assertRaisesRegex(ValueError, "source pin/status changed"):
            validate_source_status(
                "?? deploy/workloads/saturn-generic-c-1a8e9dfdc796caba512ccdff.json\n",
                "sims/firesim", allowed)

    def test_completed_s2102_sample003_is_retained_only_for_source_audit(self):
        from examples.rocket_cost_model.saturn_spec.platform import validate_source_status

        completed = "saturn-generic-c-cf3ebfc39727e1b7ccfa30a5"
        allowed = adapter.stage_workload_allowlist("tsvc-original-s2102-scale-v1")
        self.assertIn(completed, allowed)
        validate_source_status(
            "?? deploy/workloads/" + completed + ".json\n"
            "?? deploy/workloads/" + completed + "/README\n",
            "sims/firesim", allowed)
        with self.assertRaisesRegex(ValueError, "source pin/status changed"):
            validate_source_status(
                "?? deploy/workloads/saturn-generic-c-cf3ebfc39727e1b7ccfa30a6.json\n",
                "sims/firesim", allowed)

    def test_incomplete_s2102_scale_stage_is_retained_only_for_source_audit(self):
        from examples.rocket_cost_model.saturn_spec.platform import validate_source_status

        consumed = "saturn-generic-c-f895ea59de64824ebe3d1583"
        allowed = adapter.stage_workload_allowlist("tsvc-original-s2102-scale-v1")
        self.assertIn(consumed, allowed)
        validate_source_status(
            "?? deploy/workloads/" + consumed + ".json\n"
            "?? deploy/workloads/" + consumed + "/README\n",
            "sims/firesim", allowed)
        with self.assertRaisesRegex(ValueError, "source pin/status changed"):
            validate_source_status(
                "?? deploy/workloads/saturn-generic-c-neighbor.json\n",
                "sims/firesim", allowed)

    def test_s31111_timeout_descriptor_is_retained_only_for_source_status(self):
        from examples.rocket_cost_model.saturn_spec.platform import validate_source_status
        timed_out = "saturn-generic-c-056e8a376589f9758de2aa6b"
        admitted = adapter.stage_workload_allowlist("tsvc-s31111-cycle-v1")
        self.assertIn(timed_out, adapter.RETAINED_CONSUMED_GENERIC_STAGE_IDS)
        self.assertIn(timed_out, admitted)
        validate_source_status(
            "?? deploy/workloads/" + timed_out + ".json\n"
            "?? deploy/workloads/" + timed_out + "/README\n",
            "sims/firesim",
            admitted)
        with self.assertRaisesRegex(ValueError, "source pin/status changed"):
            validate_source_status(
                "?? deploy/workloads/saturn-generic-c-" + "f" * 24 + ".json\n",
                "sims/firesim",
                admitted)

    def test_original_portable_batch_descriptors_are_exact_retention_only(self):
        from examples.rocket_cost_model.saturn_spec.platform import validate_source_status
        from examples.rocket_cost_model.saturn_spec.source_status import retained_generic_workload_ids

        completed = "saturn-generic-c-2f988c458dcef7ccb287ec41"
        failed = "saturn-generic-c-861e198b60c3c40e2436cdce"
        s31111_completed = "saturn-generic-c-b9fcc7f23efb963da530cb77"
        retained = retained_generic_workload_ids()
        self.assertIn(completed, retained)
        self.assertIn(failed, retained)
        self.assertIn(s31111_completed, retained)
        for name in (completed, failed, s31111_completed):
            validate_source_status(
                "?? deploy/workloads/" + name + ".json\n"
                "?? deploy/workloads/" + name + "/README\n",
                "sims/firesim")
            for extra in ("deploy/workloads/" + name + "/unexpected.py",
                          "deploy/workloads/saturn-generic-c-" + "0" * 24 + ".json"):
                with self.assertRaisesRegex(ValueError, "source pin/status changed"):
                    validate_source_status("?? " + extra + "\n", "sims/firesim")

    def test_failed_s2102_sample_is_retained_only_as_exact_descriptor(self):
        from examples.rocket_cost_model.saturn_spec.platform import validate_source_status
        from examples.rocket_cost_model.saturn_spec.source_status import retained_generic_workload_ids
        name = "saturn-generic-c-725d620c5b5da38728d69e0f"
        self.assertIn(name, retained_generic_workload_ids())
        validate_source_status("?? deploy/workloads/" + name + ".json\n"
                               "?? deploy/workloads/" + name + "/README\n",
                               "sims/firesim")
        for path in ("deploy/workloads/" + name + "/unexpected.py",
                     "deploy/workloads/saturn-generic-c-725d620c5b5da38728d69e0e.json"):
            with self.assertRaisesRegex(ValueError, "source pin/status changed"):
                validate_source_status("?? " + path + "\n", "sims/firesim")

    def test_n24_scale_gate_failure_descriptor_is_retained_only(self):
        from examples.rocket_cost_model.saturn_spec.platform import validate_source_status
        from examples.rocket_cost_model.saturn_spec.source_status import retained_generic_workload_ids
        name = "saturn-generic-c-2894bff0fda822e803ffb330"
        self.assertIn(name, retained_generic_workload_ids())
        validate_source_status(
            "?? deploy/workloads/" + name + ".json\n"
            "?? deploy/workloads/" + name + "/README\n", "sims/firesim")
        for path in ("deploy/workloads/saturn-generic-c-2894bff0fda822e803ffb331.json",
                     "deploy/workloads/" + name + "/unexpected.py"):
            with self.assertRaisesRegex(ValueError, "source pin/status changed"):
                validate_source_status("?? " + path + "\n", "sims/firesim")

    def test_n24_reversed_sample_descriptor_is_retained_only(self):
        from examples.rocket_cost_model.saturn_spec.platform import validate_source_status
        from examples.rocket_cost_model.saturn_spec.source_status import retained_generic_workload_ids
        name = "saturn-generic-c-5721604f4b4c86fe9645c0de"
        self.assertIn(name, retained_generic_workload_ids())
        validate_source_status(
            "?? deploy/workloads/" + name + ".json\n"
            "?? deploy/workloads/" + name + "/README\n", "sims/firesim")
        for path in ("deploy/workloads/saturn-generic-c-5721604f4b4c86fe9645c0df.json",
                     "deploy/workloads/" + name + "/unexpected.py"):
            with self.assertRaisesRegex(ValueError, "source pin/status changed"):
                validate_source_status("?? " + path + "\n", "sims/firesim")

    def test_completed_s2102_scalar_iv_stage_is_retained_only(self):
        from examples.rocket_cost_model.saturn_spec.platform import validate_source_status
        from examples.rocket_cost_model.saturn_spec.source_status import retained_generic_workload_ids
        name = "saturn-generic-c-3cca39e4e3c89616af55504b"
        self.assertIn(name, retained_generic_workload_ids())
        validate_source_status(
            "?? deploy/workloads/" + name + ".json\n"
            "?? deploy/workloads/" + name + "/README\n", "sims/firesim")
        for path in ("deploy/workloads/saturn-generic-c-3cca39e4e3c89616af55504c.json",
                     "deploy/workloads/" + name + "/unexpected.py"):
            with self.assertRaisesRegex(ValueError, "source pin/status changed"):
                validate_source_status("?? " + path + "\n", "sims/firesim")

    def test_completed_comprehensive_v2_threeway_stage_is_retained_only(self):
        from examples.rocket_cost_model.saturn_spec.platform import validate_source_status
        from examples.rocket_cost_model.saturn_spec.source_status import retained_generic_workload_ids
        name = "saturn-generic-c-ff3dd26be9ad8fff6844b64a"
        self.assertIn(name, retained_generic_workload_ids())
        validate_source_status(
            "?? deploy/workloads/" + name + ".json\n"
            "?? deploy/workloads/" + name + "/README\n", "sims/firesim")
        for path in ("deploy/workloads/" + name + "/unexpected.py",
                     "deploy/workloads/saturn-generic-c-ff3dd26be9ad8fff6844b64b.json"):
            with self.assertRaisesRegex(ValueError, "source pin/status changed"):
                validate_source_status("?? " + path + "\n", "sims/firesim")

    def test_staged_only_s000_descriptor_is_exact_retention_only(self):
        from examples.rocket_cost_model.saturn_spec.platform import validate_source_status
        from examples.rocket_cost_model.saturn_spec.source_status import retained_generic_workload_ids
        name = "saturn-generic-c-6f9b355b17e28802e3246f1f"
        self.assertIn(name, retained_generic_workload_ids())
        validate_source_status(
            "?? deploy/workloads/" + name + ".json\n"
            "?? deploy/workloads/" + name + "/README\n", "sims/firesim")
        with self.assertRaisesRegex(ValueError, "source pin/status changed"):
            validate_source_status(
                "?? deploy/workloads/saturn-generic-c-6f9b355b17e28802e3246f1e.json\n",
                "sims/firesim")
        with self.assertRaisesRegex(ValueError, "source pin/status changed"):
            validate_source_status(
                "?? deploy/workloads/" + name + "/extra.txt\n", "sims/firesim")

    def test_s2102_runner_abort_descriptor_is_retained_only(self):
        from examples.rocket_cost_model.saturn_spec.platform import validate_source_status
        from examples.rocket_cost_model.saturn_spec.source_status import retained_generic_workload_ids
        name = "saturn-generic-c-0cff649596e0fec5e62184aa"
        self.assertIn(name, retained_generic_workload_ids())
        validate_source_status(
            "?? deploy/workloads/" + name + ".json\n"
            "?? deploy/workloads/" + name + "/README\n", "sims/firesim")
        for status in (
                "?? deploy/workloads/saturn-generic-c-0cff649596e0fec5e62184ab.json\n",
                "?? deploy/workloads/" + name + "/extra.txt\n"):
            with self.assertRaisesRegex(ValueError, "source pin/status changed"):
                validate_source_status(status, "sims/firesim")

    def test_fixed_application_stages_are_exact_source_status_admissions(self):
        from examples.rocket_cost_model.saturn_spec.platform import (
            _application_stage_names, validate_source_status,
        )
        from examples.rocket_cost_model.saturn_spec.source_status import retained_generic_workload_ids
        app_names = _application_stage_names()
        self.assertEqual(len(app_names), 9)
        self.assertIn("saturn-spec-c8540ab246616465d4bb4fb1", app_names)
        self.assertIn("saturn-spec-0208946cebb90a2376e1f8e0", app_names)
        self.assertTrue(all(name.startswith("saturn-spec-") for name in app_names))
        retained = sorted(retained_generic_workload_ids())
        status = "".join(
            "?? deploy/workloads/" + name + ".json\n"
            "?? deploy/workloads/" + name + "/README\n"
            for name in [*retained, *sorted(app_names)])
        validate_source_status(status, "sims/firesim")
        with self.assertRaisesRegex(ValueError, "source pin/status"):
            validate_source_status(
                status + "?? deploy/workloads/saturn-spec-" + "0" * 24 + ".json\n",
                "sims/firesim")
        with self.assertRaisesRegex(ValueError, "source pin/status"):
            validate_source_status(
                "?? deploy/workloads/" + sorted(app_names)[0] + "/unexpected.py\n",
                "sims/firesim")

    def test_platform_status_allows_only_this_generic_install(self):
        from examples.rocket_cost_model.saturn_spec.platform import validate_source_status
        admitted = "saturn-generic-c-" + "a" * 24
        validate_source_status("?? deploy/workloads/" + admitted + ".json\n"
                               "?? deploy/workloads/" + admitted + "/README\n",
                               "sims/firesim", allowed_workload=admitted)
        with self.assertRaisesRegex(ValueError, "source pin/status"):
            validate_source_status("?? deploy/workloads/" + admitted + "/unexpected.py\n",
                                   "sims/firesim", allowed_workload=admitted)
        from examples.rocket_cost_model.saturn_spec.platform import _spec_workload_names
        spec_names = sorted(_spec_workload_names())
        admitted_spec = spec_names[0]
        for path in (
                "deploy/workloads/saturn-generic-c-" + "b" * 24 + ".json",
                "deploy/workloads/unknown.json",
                "deploy/workloads/saturn-spec-" + "c" * 24 + ".json"):
            with self.assertRaisesRegex(ValueError, "source pin/status"):
                validate_source_status("?? " + path + "\n", "sims/firesim",
                                       allowed_workload=admitted)
        retained = "saturn-generic-c-" + "d" * 24
        validate_source_status(
            "?? deploy/workloads/" + admitted + ".json\n"
            "?? deploy/workloads/" + admitted + "/README\n"
            "?? deploy/workloads/" + retained + ".json\n"
            "?? deploy/workloads/" + retained + "/README\n",
            "sims/firesim", allowed_workload=[admitted, retained])
        with self.assertRaisesRegex(ValueError, "source pin/status"):
            validate_source_status("?? deploy/workloads/saturn-generic-c-" + "e" * 24 + ".json\n",
                                   "sims/firesim", allowed_workload=[admitted, retained])
        prior = adapter.TSVC_RETRY_PRIOR_STAGE_IDS
        candidate = "saturn-generic-c-" + "f" * 24
        exact = [adapter.RETAINED_GENERIC_WORKLOAD, *prior, candidate]
        validate_source_status(
            "?? deploy/workloads/" + adapter.RETAINED_GENERIC_WORKLOAD + ".json\n"
            + "".join("?? deploy/workloads/" + name + ".json\n" for name in prior)
            + "?? deploy/workloads/" + candidate + ".json\n",
            "sims/firesim", allowed_workload=exact)
        with self.assertRaisesRegex(ValueError, "source pin/status"):
            validate_source_status(
                "?? deploy/workloads/saturn-generic-c-" + "9" * 24 + ".json\n",
                "sims/firesim", allowed_workload=exact)
        with self.assertRaisesRegex(ValueError, "invalid admitted generic"):
            validate_source_status("", "sims/firesim", allowed_workload=[admitted, "other"])
        # Keep exactly manager-observed SPEC descriptors and reject an
        # unobserved SPEC ID unless the verifier is given that staged name.
        spec = "deploy/workloads/" + admitted_spec + ".json"
        validate_source_status("?? " + spec + "\n", "sims/firesim",
                               allowed_workload=admitted)
        observed_manager_status = "\n".join(
            line for name in spec_names
            for line in ("?? deploy/workloads/" + name + ".json",
                         "?? deploy/workloads/" + name + "/README"))
        validate_source_status(observed_manager_status + "\n" +
                               "?? deploy/workloads/" + adapter.RETAINED_GENERIC_WORKLOAD + ".json\n"
                               "?? deploy/workloads/" + adapter.RETAINED_GENERIC_WORKLOAD + "/README\n",
                               "sims/firesim", allowed_workload=adapter.RETAINED_GENERIC_WORKLOAD)
        fresh_spec = "saturn-spec-" + "f" * 24
        with self.assertRaisesRegex(ValueError, "source pin/status"):
            validate_source_status("?? deploy/workloads/" + fresh_spec + ".json\n",
                                   "sims/firesim")
        validate_source_status("?? deploy/workloads/" + fresh_spec + ".json\n",
                               "sims/firesim", allowed_workload=fresh_spec)
        # SPEC staging shares the pinned FireSim roots with retained generic-C
        # descriptors. The common exact-ID retention list permits those files
        # while the current SPEC stage remains an explicit admission.
        retained_generic = adapter.RETAINED_CONSUMED_GENERIC_STAGE_IDS[0]
        validate_source_status(
            "?? deploy/workloads/" + retained_generic + ".json\n"
            "?? deploy/workloads/" + retained_generic + "/README\n"
            "?? deploy/workloads/" + fresh_spec + ".json\n"
            "?? deploy/workloads/" + fresh_spec + "/README\n",
            "sims/firesim", allowed_workload=fresh_spec)
        with self.assertRaisesRegex(ValueError, "source pin/status"):
            validate_source_status(
                "?? deploy/workloads/" + retained_generic + "/unexpected.py\n"
                "?? deploy/workloads/" + fresh_spec + ".json\n",
                "sims/firesim", allowed_workload=fresh_spec)
        with self.assertRaisesRegex(ValueError, "invalid admitted generic"):
            validate_source_status("", "sims/firesim", allowed_workload="saturn-generic-c-test")

    def test_stage_wrapper_quotes_chia_path_and_fails_closed_without_policy(self):
        import yaml
        manifest = adapter.fixed_manifest("memory-stride176-cycle-v1")
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            bundle = root / "bundle"
            (bundle / "programs").mkdir(parents=True)
            (bundle / "manifest.json").write_text(json.dumps(manifest))
            for variant in manifest["variants"].values():
                (bundle / variant["path"]).write_bytes(b"synthetic ELF bytes")
            chipyard = root / "chipyard"
            chia = root / "chia_262"
            runtime_policy = chia / "chia/firesim/runtime_policy.py"
            runtime_policy.parent.mkdir(parents=True)
            runtime_policy.write_text("# test runtime policy\n")
            runtime = root / "runtime.yaml"
            runtime.write_text(yaml.safe_dump({"run_farm": {}, "metasimulation": {},
                                               "target_config": {}, "workload": {}}))
            boot, probe, bundle_tar = root / "boot.bin", root / "probe", root / "driver.tar"
            boot.write_bytes(b"accepted boot")
            probe.write_bytes(b"RVV probe")
            bundle_tar.write_bytes(b"driver bundle")
            manager_adapter = root / "native-adapter.py"
            manager_adapter.write_text(
                "'config_runtime_saturn_gate.yaml'\n'config_hwdb.yaml'\n"
                'FIRESIM_DIR = "/home/ray/firesim"\n'
                'DEPLOY_DIR = f"{FIRESIM_DIR}/deploy"\n'
                "system_known_hosts='/home/ubuntu/.ssh/known_hosts'\n")
            site = {"worker_id": "i-06397d31ea48ce801", "chipyard_root": str(chipyard),
                    "worker_ip": "192.0.2.10", "known_hosts": str(root / "known_hosts"),
                    "artifacts": {
                        "driver": {"sha256": adapter.DRIVER_SHA},
                        "base_bootbinary": {"path": str(boot),
                                             "sha256": adapter.sha256(boot)},
                        "runtime_template": {"path": str(runtime)},
                        "rvv_probe": {"path": str(probe)},
                        "driver_bundle": {"path": str(bundle_tar)},
                        "native_manager_adapter": {"path": str(manager_adapter)}}}
            platform_path = root / "platform.json"
            platform_path.write_text("{}\n")
            with mock.patch.object(adapter, "verify_bundle", return_value={
                    "schema": "saturn-generic-c-intake-v1",
                    "workload_id": manifest["workload_id"],
                    "manifest_sha256": adapter.sha256(bundle / "manifest.json"),
                    "elf_sha256": {name: item["elf_sha256"]
                                   for name, item in manifest["variants"].items()}}), \
                 mock.patch.object(adapter, "verify_platform", return_value=site) as platform_check:
                plan = adapter.stage(bundle, platform_path, root / "stage")
                diagnostic_plan = adapter.stage(
                    bundle, platform_path, root / "stage-diagnostic",
                    progress_interval_seconds=60)
            self.assertEqual(platform_check.call_count, 4)
            self.assertEqual(platform_check.call_args_list[1].kwargs["allowed_workload"],
                             adapter.stage_workload_allowlist(manifest["workload_id"],
                                                               plan["name"]))
            self.assertEqual(platform_check.call_args_list[3].kwargs["allowed_workload"],
                             adapter.stage_workload_allowlist(manifest["workload_id"],
                                                               diagnostic_plan["name"]))
            self.assertEqual(plan["platform"], plan["platform_path"])
            wrapper = root / "stage/native-manager-staged.py"
            source = wrapper.read_text()
            compile(source, str(wrapper), "exec")
            self.assertIn("sys.path.insert(0, " + repr(str(chia.resolve())) + ")", source)
            self.assertIn(str(chipyard.resolve() / "sims/firesim"), source)
            self.assertNotIn("/home/ray/firesim", source)
            self.assertEqual(plan["firesim_dir"], str(chipyard.resolve() / "sims/firesim"))
            self.assertEqual(plan["chia_runtime_policy_path"], str(runtime_policy.resolve()))
            self.assertEqual(plan["chia_runtime_policy_sha256"], adapter.sha256(runtime_policy))
            self.assertEqual(diagnostic_plan["execution_mode"], "progress-diagnostic")
            self.assertEqual(diagnostic_plan["identity"]["progress_interval_seconds"], 60)
            self.assertNotEqual(diagnostic_plan["image_id"], plan["image_id"])
            diagnostic_runner = (root / "stage-diagnostic/overlay/root/saturn-generic-c/run.sh").read_text()
            self.assertIn("SATURN_ROLE_PROGRESS", diagnostic_runner)
            self.assertIn("sleep 60", diagnostic_runner)
            plan_path = root / "stage/plan.json"
            original_plan = plan_path.read_text()
            tampered_plan = json.loads(original_plan)
            tampered_plan["firesim_dir"] = str(root / "different-fireSim-root")
            plan_path.write_text(json.dumps(tampered_plan, indent=2) + "\n")
            with mock.patch.object(adapter, "verify_platform", return_value=site):
                with self.assertRaisesRegex(ValueError, "manager FireSim root"):
                    adapter.verify_stage(root / "stage")
            plan_path.write_text(original_plan)
            tampered_platform = json.loads(original_plan)
            tampered_platform["platform"] = str(root / "different-platform.json")
            plan_path.write_text(json.dumps(tampered_platform, indent=2) + "\n")
            with mock.patch.object(adapter, "verify_platform", return_value=site):
                with self.assertRaisesRegex(ValueError, "platform aliases differ"):
                    adapter.verify_stage(root / "stage")
            plan_path.write_text(original_plan)
            runtime_policy.unlink()
            with mock.patch.object(adapter, "verify_platform", return_value=site), \
                 mock.patch.object(adapter, "verify_bundle", return_value=plan["bundle"]):
                with self.assertRaisesRegex(ValueError, "runtime policy changed"):
                    adapter.verify_stage(root / "stage")

    def valid_stdout(self):
        manifest = adapter.fixed_manifest()
        correctness, measurement = manifest["correctness"], manifest["measurement"]
        out = io.StringIO()
        out.write(correctness["stdout_line"] + "\n")
        out.write(f"# {measurement['protocol']},N={correctness['n']},repetitions={measurement['calls_per_sample']},trials={measurement['trials_per_kernel']},expected={correctness['expected_repeated_sum']}\n")
        out.write(",".join(adapter.CSV_COLUMNS) + "\n")
        writer = csv.writer(out, lineterminator="\n")
        for trial in range(measurement["trials_per_kernel"]):
            for kernel in adapter.KERNELS:
                raw, control = 10000 + trial, 1000
                writer.writerow([kernel, trial, measurement["calls_per_sample"], raw, control,
                                 raw-control, f"{raw/measurement['calls_per_sample']:.3f}",
                                 f"{(raw-control)/measurement['calls_per_sample']:.3f}"])
        return out.getvalue()

    def valid_stride_stdout(self):
        manifest = adapter.fixed_manifest("memory-stride176-cycle-v1")
        out = io.StringIO()
        out.write("\n".join(manifest["correctness"]["prefix_lines"]) + "\n")
        writer = csv.DictWriter(out, fieldnames=manifest["measurement"]["csv_columns"],
                                lineterminator="\n")
        for n in manifest["measurement"]["trip_counts"]:
            for trial in range(manifest["measurement"]["trials_per_kernel"]):
                raw, control = 8000 + n + trial, 500
                writer.writerow({"kernel": manifest["measurement"]["case_name"], "n": n,
                                 "trial": trial, "order": trial & 1,
                                 "repetitions": manifest["measurement"]["calls_per_sample"],
                                 "raw_cycles": raw, "control_cycles": control,
                                 "adjusted_cycles": raw-control,
                                 "raw_cycles_per_call": f"{raw/4096:.3f}",
                                 "control_cycles_per_call": f"{control/4096:.3f}",
                                 "adjusted_cycles_per_call": f"{(raw-control)/4096:.3f}"})
        return out.getvalue()

    def valid_arithmetic_boundary_stdout(self):
        manifest = adapter.fixed_manifest("arithmetic-autovec-boundary-cycle-v2")
        out = io.StringIO()
        out.write("\n".join(manifest["correctness"]["prefix_lines"]) + "\n")
        writer = csv.writer(out, lineterminator="\n")
        kernels = manifest["measurement"]["kernels"]
        calls = manifest["measurement"]["calls_per_sample"]
        for sample in range(manifest["measurement"]["trials_per_kernel"]):
            for offset in range(len(kernels)):
                index = (offset + sample) % len(kernels)
                raw, control = 10000 + sample + index, 500
                writer.writerow([kernels[index], sample, (sample + index) & 1,
                                 calls, raw, control, raw - control])
        return out.getvalue()

    def valid_comprehensive_v2_stdout(self, role="v2_primary"):
        manifest = adapter.fixed_manifest("comprehensive-v2-mixed-cycle-v1")
        checksum = manifest["correctness"]["expected_checksum"]
        out = [f"V2_MIXED_RESULT|status=pass|role={role}|checksum={checksum}",
               "COUNTER_SCALE|iterations=8192,16384,32768|cycles=100000,200000,400000|"
               "checksum=c83e83457bbb8d3d,f42ac9560e99a0ae,d5ba667db978d09c",
               "COUNTER_SCALE_SUMMARY|ratio2=2.000000|ratio4=4.000000|status=pass",
               "COUNTER_GATE|pass|timing=enabled",
               ",".join(manifest["measurement"]["csv_columns"])]
        writer = io.StringIO()
        csv_writer = csv.writer(writer, lineterminator="\n")
        for trial in range(manifest["measurement"]["trials_per_kernel"]):
            for kernel in manifest["measurement"]["kernels"]:
                reps = manifest["measurement"]["repetitions_by_kernel"][kernel]
                raw, control = 10000 + trial, 500
                csv_writer.writerow([kernel, trial, trial & 1, reps, raw, control,
                                     raw - control])
        out.extend(writer.getvalue().splitlines())
        out.append(f"V2_MIXED_POST_ORACLE|status=pass|checksum={checksum}")
        return "\n".join(out) + "\n"

    def valid_s114_bounded_stdout(self, gate_cycles=(100000, 200000)):
        manifest = adapter.fixed_manifest("s114-bounded-cycle-v1")
        out = ["SATURN_S114_PROGRESS|phase=main-entry"]
        for count, cycles in zip(manifest["measurement"]["counter_scale_work"],
                                 gate_cycles, strict=True):
            out.append(f"SATURN_S114_COUNTER_SCALE|work={count}|cycles={cycles}")
        if not all(gate_cycles):
            out.append("SATURN_S114_COUNTER_SCALE_FAIL|zero-delta")
            timing_valid = False
        else:
            ratio = gate_cycles[1] / gate_cycles[0]
            out += [f"SATURN_S114_COUNTER_SCALE_RATIO|{ratio:.6f}"]
            timing_valid = (manifest["measurement"]["counter_scale_ratio_min"]
                            <= ratio <= manifest["measurement"]["counter_scale_ratio_max"])
            out.append("SATURN_S114_COUNTER_SCALE_PASS" if timing_valid
                       else "SATURN_S114_COUNTER_SCALE_FAIL|ratio")
        last_checksum = "0000000000000000"
        for n in manifest["measurement"]["outer_limits"]:
            reps = manifest["measurement"]["repetitions_by_outer_limit"][str(n)]
            for trial in range(manifest["measurement"]["trials"]):
                checksum = f"{n:04x}{trial:04x}" + "a" * 8
                last_checksum = checksum
                out += [f"SATURN_S114_PROGRESS|phase=kernel-start|n={n}|trial={trial}",
                        f"SATURN_S114_BOUNDED_RESULT|n={n}|trial={trial}|repetitions={reps}|checksum={checksum}"]
                if timing_valid:
                    out.append(f"SATURN_S114_BOUNDED_CYCLE|n={n}|trial={trial}|repetitions={reps}|cycles={1000+n+trial}")
        out.append(f"SATURN_S114_BOUNDED_PASS|timing_valid={int(timing_valid)}|checksum={last_checksum}")
        return "\n".join(out) + "\n"

    def test_fixed_manifest_accepts_only_checked_in_contract(self):
        self.assertEqual(adapter.validate_manifest(adapter.fixed_manifest()), adapter.fixed_manifest())
        arithmetic = adapter.fixed_manifest("arithmetic-autovec-boundary-cycle-v2")
        self.assertEqual(adapter.validate_manifest(arithmetic), arithmetic)
        with self.assertRaisesRegex(ValueError, "not admitted"):
            adapter.fixed_manifest("arithmetic-autovec-boundary-cycle-v1")
        changed = dict(adapter.fixed_manifest())
        changed["measurement"] = dict(changed["measurement"], calls_per_sample=1)
        with self.assertRaisesRegex(ValueError, "fixed"):
            adapter.validate_manifest(changed)

    def test_comprehensive_v2_manifest_is_fixed_and_balances_role_order(self):
        manifest = adapter.fixed_manifest("comprehensive-v2-mixed-cycle-v1")
        self.assertEqual(adapter.validate_manifest(manifest), manifest)
        self.assertEqual(len(manifest["variants"]), 7)
        self.assertIn("stock", manifest["variants"])
        self.assertIn("v2_primary", manifest["variants"])
        self.assertFalse(manifest["measurement"]["hardware_cycle_semantics_verified"])
        self.assertEqual(set(manifest["measurement"]["role_order_by_sample"]["0"]),
                         set(manifest["variants"]))
        self.assertEqual(manifest["measurement"]["role_order_by_sample"]["1"],
                         list(reversed(manifest["measurement"]["role_order_by_sample"]["0"])))
        for sample in (0, 1):
            runner = adapter._runner({"workload_id": manifest["workload_id"],
                                      "sample": sample, "nonce": f"mixed-{sample}"})
            actual = sorted(manifest["variants"],
                            key=lambda role: runner.index(f"SATURN_ROLE_BEGIN|{role}|"))
            self.assertEqual(actual, manifest["measurement"]["role_order_by_sample"][str(sample)])
        self.assertIn(manifest["workload_id"], adapter.LOCKED_ROOTFS_OVERLAY_WORKLOADS)
        with self.assertRaisesRegex(ValueError, "not admitted"):
            adapter.fixed_manifest("comprehensive-v2-mixed-cycle-v2")

    def test_comprehensive_structural_v2_threeway_manifest_and_parser_are_fixed(self):
        workload = "comprehensive-structural-v2-threeway-cycle-v1"
        manifest = adapter.fixed_manifest(workload)
        self.assertEqual(adapter.validate_manifest(manifest), manifest)
        self.assertEqual(set(manifest["variants"]), {
            "stock", "numerical_only_28", "v2_primary",
            "comprehensive_structural_v2",
        })
        self.assertEqual(manifest["correctness"]["expected_role_count"], 4)
        self.assertIn(
            "examples/rocket_cost_model/candidates/saturn-comprehensive-v2/"
            "profiles/comprehensive-structural-v2-experimental.json",
            manifest["source"]["profile_sha256"],
        )
        self.assertIn(workload, adapter.LOCKED_ROOTFS_OVERLAY_WORKLOADS)
        self.assertEqual(
            manifest["measurement"]["role_order_by_sample"]["1"],
            list(reversed(manifest["measurement"]["role_order_by_sample"]["0"])),
        )
        stdout = self.valid_comprehensive_v2_stdout("comprehensive_structural_v2")
        result = adapter.validate_cycle_stdout(
            stdout, manifest, selector="comprehensive_structural_v2")
        self.assertTrue(result["correctness_passed"])
        self.assertTrue(result["timing_valid"])
        self.assertEqual(result["row_count"], 30)
        with self.assertRaisesRegex(ValueError, "misattributed"):
            adapter.validate_cycle_stdout(stdout, manifest, selector="stock")

    def test_shorttrip_direct_strided_contract_is_fixed_and_binds_local_evidence(self):
        manifest = adapter.fixed_manifest("direct-strided-shorttrip-request-v1")
        self.assertEqual(adapter.validate_manifest(manifest), manifest)
        self.assertEqual(set(manifest["variants"]),
                         {"scalar", "stock", "parent", "request2", "shorttrip"})
        self.assertEqual(manifest["measurement"]["kernels"], [
            "stride64-one-n8", "stride64-one-n16", "stride64-one-n32",
            "stride512-one-n8", "stride512-one-n16", "stride512-one-n32",
            "stride64-two-n8", "stride64-two-n16", "stride64-two-n32"])
        self.assertFalse(manifest["measurement"]["hardware_cycle_semantics_verified"])
        self.assertFalse(manifest["measurement"]["timing_valid_for_final_claim"])
        for field in ("candidate_patch_path", "local_validation_path"):
            path = Path(__file__).resolve().parents[5] / manifest["source"][field]
            self.assertTrue(path.is_file())
            hash_field = field.replace("_path", "_sha256")
            self.assertEqual(adapter.sha256(path), manifest["source"][hash_field])

    def test_shorttrip_direct_strided_fixed_stdout_has_complete_matrix(self):
        manifest = adapter.fixed_manifest("direct-strided-shorttrip-request-v1")
        lines = list(manifest["correctness"]["prefix_lines"])
        for trial in range(manifest["measurement"]["trials_per_kernel"]):
            for kernel in manifest["measurement"]["kernels"]:
                lines.append(
                    f"{kernel},{trial},{trial & 1},128,10000,1000,9000,"
                    "78.125000,7.812500,70.312500")
        output = "\n".join(lines) + "\n"
        parsed = adapter.validate_cycle_stdout(output, manifest)
        self.assertEqual(parsed["row_count"], 45)
        self.assertFalse(manifest["measurement"]["hardware_cycle_semantics_verified"])
        with self.assertRaises(ValueError):
            adapter.validate_cycle_stdout(output + "unexpected\n", manifest)

    def test_n24_request_contract_binds_three_distinct_roles_and_proposal(self):
        manifest = adapter.fixed_manifest("direct-strided-request-n24-v1")
        self.assertEqual(adapter.validate_manifest(manifest), manifest)
        self.assertIn(manifest["workload_id"], adapter.LOCKED_ROOTFS_OVERLAY_WORKLOADS)
        self.assertEqual(set(manifest["variants"]), {"parent", "request2", "scalar"})
        self.assertEqual(manifest["measurement"]["role_order_by_sample"]["0"],
                         ["parent", "request2", "scalar"])
        self.assertEqual(manifest["measurement"]["role_order_by_sample"]["1"],
                         ["scalar", "request2", "parent"])
        for sample, expected in ((0, ["parent", "request2", "scalar"]),
                                 (1, ["scalar", "request2", "parent"])):
            runner = adapter._runner({"workload_id": manifest["workload_id"],
                                      "sample": sample, "nonce": "test"})
            actual = sorted(manifest["variants"],
                            key=lambda role: runner.index(f"SATURN_ROLE_BEGIN|{role}|"))
            self.assertEqual(actual, expected)
        with self.assertRaisesRegex(ValueError, "fixed balanced role order"):
            adapter._runner({"workload_id": manifest["workload_id"], "sample": 2,
                             "nonce": "test"})

    def test_n24_uart_role_markers_follow_sample_balancing_order(self):
        manifest = adapter.fixed_manifest("direct-strided-request-n24-v1")
        identity = {"workload_id": manifest["workload_id"], "sample": 1,
                    "nonce": "sample-one", "progress_interval_seconds": 0}
        lines = ["SATURN_GENERIC_C_BEGIN|workload=direct-strided-request-n24-v1|"
                 "sample=1|nonce=sample-one",
                 "SATURN_GENERIC_C_PROBE_PASS|sha=" + "0" * 64]
        for name in manifest["measurement"]["role_order_by_sample"]["1"]:
            variant = manifest["variants"][name]
            lines.extend((f"SATURN_ROLE_BEGIN|{name}|elf={variant['elf_sha256']}",
                          f"SATURN_ROLE_END|{name}|status=0"))
        lines.append("SATURN_GENERIC_C_COLLECTION=0")
        parsed = adapter.validate_guest_progress_markers("\n".join(lines), identity, manifest)
        self.assertEqual(list(parsed["roles"]), ["scalar", "request2", "parent"])

        wrong_order = [lines[0], lines[1]]
        for name in manifest["measurement"]["role_order_by_sample"]["0"]:
            variant = manifest["variants"][name]
            wrong_order.extend((f"SATURN_ROLE_BEGIN|{name}|elf={variant['elf_sha256']}",
                                 f"SATURN_ROLE_END|{name}|status=0"))
        wrong_order.append("SATURN_GENERIC_C_COLLECTION=0")
        with self.assertRaisesRegex(ValueError, "role-entry marker/order"):
            adapter.validate_guest_progress_markers("\n".join(wrong_order), identity, manifest)

    def test_n24_counter_gate_suppresses_rows_on_failure_and_accepts_complete_pass(self):
        manifest = adapter.fixed_manifest("direct-strided-request-n24-v1")
        measurement = manifest["measurement"]
        kernels = measurement["kernels"]
        checksums = measurement["counter_scale"]["expected_checksums"]

        def output(pass_scale):
            lines = []
            cycles = (1000, 2000, 4000) if pass_scale else (1000, 1000, 1000)
            for kernel in kernels:
                for calls, count_cycles, checksum in zip(
                        measurement["counter_scale"]["calls"], cycles,
                        checksums[kernel], strict=True):
                    lines.append(f"N24_COUNTER_SCALE|kernel={kernel}|calls={calls}|"
                                 f"cycles={count_cycles}|checksum={checksum}")
                ratio2, ratio4 = ((2.0, 4.0) if pass_scale else (1.0, 1.0))
                lines.append(f"N24_COUNTER_SCALE_SUMMARY|kernel={kernel}|ratio2={ratio2:.6f}|"
                             f"ratio4={ratio4:.6f}|status={'pass' if pass_scale else 'fail'}")
            lines.append("N24_COUNTER_GATE|status=" + ("pass|timing=enabled" if pass_scale
                                                       else "fail|timing=not-run"))
            lines.extend(f"DIRECT_STRIDED_N24|case={kernel}|status=pass" for kernel in kernels)
            lines.append("DIRECT_STRIDED_N24|result=complete|failed_cases=0|scale_failures="
                         + ("0" if pass_scale else "4"))
            lines.append("# direct-strided-request-n24-v1,calls=128,trials=5,ordered-fence=iorw")
            lines.append(",".join(measurement["csv_columns"]))
            if pass_scale:
                for trial in range(measurement["trials_per_kernel"]):
                    for kernel in kernels:
                        lines.append(f"{kernel},{trial},{trial % 2},128,10000,1000,9000,"
                                     "78.125000,7.812500,70.312500")
            return "\n".join(lines) + "\n"

        failed = adapter.validate_cycle_stdout(output(False), manifest)
        self.assertTrue(failed["correctness_passed"])
        self.assertEqual(failed["row_count"], 0)
        passed = adapter.validate_cycle_stdout(output(True), manifest)
        self.assertEqual(passed["row_count"], 20)
        self.assertFalse(passed["timing_valid"])
        malformed = output(False).replace("scale_failures=4", "scale_failures=0")
        with self.assertRaisesRegex(ValueError, "failure count"):
            adapter.validate_cycle_stdout(malformed, manifest)

    def test_original_portable_tsvc_s000_contract_and_full_array_parser(self):
        manifest = adapter.fixed_manifest("tsvc-original-s000-v1")
        self.assertEqual(adapter.validate_manifest(manifest), manifest)
        self.assertEqual(set(manifest["variants"]), {"scalar", "stock"})
        self.assertEqual(manifest["codegen_aliases"]["saturn-refv256d128"], "stock")
        self.assertEqual(manifest["source"]["capture_date"], "2022-10-06")
        output = manifest["correctness"]["full_array_fnv1a64"]
        text = (f"TSVC_ORIGINAL_RESULT|kernel=s000|cycles=12345|actual_fnv={output}"
                f"|expected_fnv={output}|mismatches=0\n")
        parsed = adapter.validate_cycle_stdout(text, manifest, selector="s000")
        self.assertEqual(parsed["status"], "correct-exploratory-cycles")
        self.assertEqual(parsed["cycles"], 12345)
        self.assertFalse(parsed["timing_valid"])
        for invalid in (
                text.replace("mismatches=0", "mismatches=1"),
                text.replace(f"expected_fnv={output}", "expected_fnv=0000000000000000"),
                text.replace("cycles=12345", "cycles=0"),
                text + text,
        ):
            with self.assertRaises(ValueError):
                adapter.validate_cycle_stdout(invalid, manifest, selector="s000")
        with self.assertRaisesRegex(ValueError, "selector"):
            adapter.validate_cycle_stdout(text, manifest, selector="s112")

    def test_original_portable_tsvc_s111_contract_and_full_array_parser(self):
        manifest = adapter.fixed_manifest("tsvc-original-s111-v1")
        self.assertEqual(adapter.validate_manifest(manifest), manifest)
        self.assertEqual(manifest["dimensions"]["kernel"], "s111")
        self.assertEqual(set(manifest["variants"]), {"scalar", "stock"})
        self.assertEqual(manifest["codegen"]["scalar"]["rvv_instructions"], False)
        output = manifest["correctness"]["full_array_fnv1a64"]
        text = (f"TSVC_ORIGINAL_RESULT|kernel=s111|cycles=23456|actual_fnv={output}"
                f"|expected_fnv={output}|mismatches=0\n")
        parsed = adapter.validate_cycle_stdout(text, manifest, selector="s111")
        self.assertEqual(parsed["status"], "correct-exploratory-cycles")
        self.assertEqual(parsed["cycles"], 23456)
        self.assertFalse(parsed["timing_valid"])
        with self.assertRaisesRegex(ValueError, "selector"):
            adapter.validate_cycle_stdout(text, manifest, selector="s000")
        with self.assertRaisesRegex(ValueError, "oracle"):
            adapter.validate_cycle_stdout(
                text.replace(f"actual_fnv={output}", "actual_fnv=0000000000000000"),
                manifest, selector="s111")

    def test_original_portable_tsvc_s112_contract_and_full_array_parser(self):
        manifest = adapter.fixed_manifest("tsvc-original-s112-v1")
        self.assertEqual(adapter.validate_manifest(manifest), manifest)
        self.assertEqual(manifest["dimensions"]["kernel"], "s112")
        self.assertEqual(set(manifest["variants"]), {"scalar", "stock", "saturn"})
        self.assertFalse(manifest["codegen"]["scalar"]["rvv_instructions_in_kernel_function"])
        source = (adapter.HERE.parents[3] / "examples/rocket_cost_model/microbench"
                  / "compiler_kernels_c/tsvc_original_s112_v1/kernel_s112.c").read_text()
        self.assertNotIn("riscv_vector.h", source)
        self.assertNotIn("__riscv_", source)
        output = manifest["correctness"]["full_array_fnv1a64"]
        text = (f"TSVC_ORIGINAL_RESULT|kernel=s112|cycles=23456|actual_fnv={output}"
                f"|expected_fnv={output}|mismatches=0\n")
        parsed = adapter.validate_cycle_stdout(text, manifest, selector="s112")
        self.assertEqual(parsed["status"], "correct-exploratory-cycles")
        self.assertEqual(parsed["cycles"], 23456)
        self.assertFalse(parsed["timing_valid"])
        with self.assertRaisesRegex(ValueError, "selector"):
            adapter.validate_cycle_stdout(text, manifest, selector="s111")
        with self.assertRaisesRegex(ValueError, "oracle"):
            adapter.validate_cycle_stdout(
                text.replace(f"actual_fnv={output}", "actual_fnv=0000000000000000"),
                manifest, selector="s112")

    def test_original_portable_tsvc_s2102_request_boundary_contract(self):
        manifest = adapter.fixed_manifest("tsvc-original-s2102-v1")
        self.assertEqual(adapter.validate_manifest(manifest), manifest)
        self.assertEqual(manifest["dimensions"]["kernel"], "s2102")
        self.assertEqual(set(manifest["variants"]), {"scalar", "request0"})
        self.assertEqual(manifest["dimensions"]["outer_loop_count"], 100)
        self.assertEqual(manifest["codegen_aliases"]["saturn-parent-request1"], "scalar")
        self.assertIn("vsse32.v", manifest["codegen"]["request0"]["key_instruction"])
        source = (adapter.HERE.parents[3] / "examples/rocket_cost_model/microbench"
                  / "compiler_kernels_c/tsvc_original_s2102_v1/kernel_s2102.c").read_text()
        self.assertNotIn("riscv_vector.h", source)
        self.assertNotIn("__riscv_", source)
        support = (adapter.HERE.parents[3] / "examples/rocket_cost_model/microbench"
                   / "compiler_kernels_c/tsvc_original_s2102_v1/support.c").read_text()
        self.assertNotIn("open(", support)
        self.assertIn("progress_fd = STDERR_FILENO", support)
        output = manifest["correctness"]["full_array_fnv1a64"]
        text = (f"TSVC_ORIGINAL_RESULT|kernel=s2102|cycles=34567|actual_fnv={output}"
                f"|expected_fnv={output}|mismatches=0\n")
        parsed = adapter.validate_cycle_stdout(text, manifest, selector="s2102")
        self.assertEqual(parsed["status"], "correct-exploratory-cycles")
        self.assertFalse(parsed["timing_valid"])
        with self.assertRaisesRegex(ValueError, "selector"):
            adapter.validate_cycle_stdout(text, manifest, selector="s000")
        with self.assertRaisesRegex(ValueError, "oracle"):
            adapter.validate_cycle_stdout(
                text.replace(f"actual_fnv={output}", "actual_fnv=0000000000000000"),
                manifest, selector="s2102")

    def test_original_s2102_store_split_contract_is_exact_and_correctness_gated(self):
        manifest = adapter.fixed_manifest("tsvc-original-s2102-store-split-v1")
        self.assertEqual(adapter.validate_manifest(manifest), manifest)
        self.assertEqual(set(manifest["variants"]), {"parent", "store-request0"})
        self.assertEqual(manifest["dimensions"]["kernel"], "s2102")
        self.assertEqual(manifest["measurement"]["hardware_cycle_semantics_verified"], False)
        self.assertEqual(manifest["codegen_aliases"]["stock-rocket"], "parent")
        self.assertEqual(manifest["codegen"]["parent"]["vector_body_cost"], 9)
        self.assertEqual(manifest["codegen"]["store-request0"]["vector_body_cost"], 1)
        self.assertEqual(manifest["codegen"]["store-request0"]["key_instruction"], "vsse32.v")

        source_root = (adapter.HERE.parents[3] / "examples/rocket_cost_model/microbench"
                       / "compiler_kernels_c/tsvc_original_s2102_v1")
        kernel = (source_root / "kernel_s2102.c").read_text()
        build = (source_root / "build_roles_store_split.sh").read_text()
        self.assertNotIn("riscv_vector.h", kernel)
        self.assertNotIn("__riscv_", kernel)
        self.assertIn("riscv-saturn-direct-strided-store-request-cost=1", build)
        self.assertIn("riscv-saturn-direct-strided-store-request-cost=0", build)
        repo = adapter.HERE.parents[3]
        model = repo / "examples/rocket_cost_model/candidates/saturn-direct-strided-store-request-v1"
        profiles = repo / "examples/rocket_cost_model/candidates/saturn-memory-cost-profile-v1"
        self.assertEqual(adapter.sha256(model / "store-request-v1.patch"),
                         manifest["build"]["patch_sha256"])
        self.assertEqual(adapter.sha256(profiles / "profile-v2-parent.json"),
                         manifest["build"]["profiles"]["parent"]["sha256"])
        self.assertEqual(adapter.sha256(profiles / "profile-v2-store-request0.json"),
                         manifest["build"]["profiles"]["store_request0"]["sha256"])

        output = manifest["correctness"]["full_array_fnv1a64"]
        text = (f"TSVC_ORIGINAL_RESULT|kernel=s2102|cycles=34567|actual_fnv={output}"
                f"|expected_fnv={output}|mismatches=0\n")
        parsed = adapter.validate_cycle_stdout(text, manifest, selector="s2102")
        self.assertEqual(parsed["status"], "correct-exploratory-cycles")
        self.assertFalse(parsed["timing_valid"])
        with self.assertRaisesRegex(ValueError, "oracle"):
            adapter.validate_cycle_stdout(
                text.replace(f"actual_fnv={output}", "actual_fnv=0000000000000000"),
                manifest, selector="s2102")

        current = "saturn-generic-c-" + "a" * 24
        allowed = adapter.stage_workload_allowlist(manifest["workload_id"], current)
        self.assertEqual(allowed[-1], current)
        with self.assertRaisesRegex(ValueError, "generic C lane"):
            adapter.stage_workload_allowlist(manifest["workload_id"].replace("v1", "v2"))

    def test_original_s2102_store_split_reverse_contract_changes_order_only(self):
        parent = adapter.fixed_manifest("tsvc-original-s2102-store-split-v1")
        reverse = adapter.fixed_manifest("tsvc-original-s2102-store-split-reverse-v1")
        self.assertEqual(adapter.validate_manifest(reverse), reverse)
        self.assertEqual(list(reverse["variants"]), ["store-request0", "parent"])
        self.assertEqual(reverse["runner_contract"]["execution_order"],
                         ["store-request0", "parent"])
        for key in ("source", "build", "dimensions", "correctness", "progress"):
            self.assertEqual(reverse[key], parent[key], key)
        self.assertEqual(reverse["variants"], {
            key: parent["variants"][key] for key in ("store-request0", "parent")})
        identity = {"workload_id": reverse["workload_id"], "sample": 2,
                    "nonce": "s2102-reverse-order-repeat", "progress_interval_seconds": 0}
        runner = adapter._runner(identity)
        first = runner.index("SATURN_ROLE_BEGIN|store-request0|")
        second = runner.index("SATURN_ROLE_BEGIN|parent|")
        self.assertLess(first, second)

    def test_original_s2102_scale_contract_checks_cycles_and_full_array(self):
        manifest = adapter.fixed_manifest("tsvc-original-s2102-scale-v1")
        self.assertEqual(adapter.validate_manifest(manifest), manifest)
        self.assertEqual(manifest["dimensions"]["sweep_counts"], [25, 50, 100])
        self.assertEqual(list(manifest["variants"]), ["parent", "store-request0"])
        oracle = manifest["correctness"]["full_array_fnv1a64"]

        def transcript(cycles, gate):
            rows = [
                f"TSVC_ORIGINAL_SCALE_RESULT|kernel=s2102|sweeps={sweeps}|cycles={value}"
                f"|actual_fnv={oracle}|expected_fnv={oracle}|mismatches=0"
                for sweeps, value in zip((25, 50, 100), cycles)
            ]
            rows.append(
                "TSVC_COUNTER_SCALE|kernel=s2102|sweeps=25,50,100|cycles="
                + ",".join(map(str, cycles)) + "|gate=" + gate)
            return "\n".join(rows) + "\n"

        passing = adapter._validate_tsvc_original_s2102_scale_stdout(
            transcript([1000, 2000, 4000], "pass"), manifest, "s2102")
        self.assertEqual(passing["counter_scale"]["status"], "pass")
        self.assertFalse(passing["timing_valid"])
        self.assertEqual(passing["cycles_by_sweeps"], {25: 1000, 50: 2000, 100: 4000})

        failed = adapter._validate_tsvc_original_s2102_scale_stdout(
            transcript([1000, 1500, 4000], "fail"), manifest, "s2102")
        self.assertEqual(failed["status"], "correct-counter-scale-fail")
        with self.assertRaisesRegex(ValueError, "disagrees"):
            adapter._validate_tsvc_original_s2102_scale_stdout(
                transcript([1000, 1500, 4000], "pass"), manifest, "s2102")
        with self.assertRaisesRegex(ValueError, "oracle"):
            adapter._validate_tsvc_original_s2102_scale_stdout(
                transcript([1000, 2000, 4000], "pass").replace(
                    f"actual_fnv={oracle}", "actual_fnv=0000000000000000"),
                manifest, "s2102")

    def test_s2102_scalar_iv_boundary_contract_binds_two_oracles_and_exact_roles(self):
        manifest = adapter.fixed_manifest(
            "tsvc-original-s2102-scalar-iv-boundary-v1")
        self.assertEqual(adapter.validate_manifest(manifest), manifest)
        self.assertIn(manifest["workload_id"], adapter.LOCKED_ROOTFS_OVERLAY_WORKLOADS)
        self.assertEqual(manifest["dimensions"]["len_2d"], [23, 24])
        self.assertEqual(manifest["dimensions"]["sweep_counts"], [100, 200, 400])
        self.assertEqual(set(manifest["variants"]), {
            "n23-stock", "n23-parent", "n23-scalar-iv",
            "n24-stock", "n24-parent", "n24-scalar-iv"})
        self.assertEqual(manifest["codegen_aliases"], {
            "n23-scalar": "n23-parent", "n24-scalar": "n24-parent"})
        self.assertEqual(manifest["runner_contract"]["execution_order"],
                         list(manifest["variants"]))

        for role, expected in manifest["correctness"][
                "expected_full_array_fnv1a64_by_variant"].items():
            variant = manifest["variants"][role]
            self.assertEqual(variant["expected_full_array_fnv1a64"], expected)
            self.assertEqual(variant["selector"], "s2102")
            self.assertEqual(variant["role"], role)
            oracle = expected
            cycles = [10000, 20000, 40000]
            rows = [
                f"TSVC_ORIGINAL_SCALE_RESULT|kernel=s2102|sweeps={count}"
                f"|cycles={value}|actual_fnv={oracle}|expected_fnv={oracle}|mismatches=0"
                for count, value in zip((100, 200, 400), cycles)
            ]
            rows.append(
                "TSVC_COUNTER_SCALE|kernel=s2102|sweeps=100,200,400|cycles="
                + ",".join(map(str, cycles)) + "|gate=pass")
            parsed = adapter._validate_tsvc_original_s2102_scale_stdout(
                "\n".join(rows) + "\n", manifest, "s2102",
                expected_hash=variant["expected_full_array_fnv1a64"])
            self.assertEqual(parsed["status"], "correct-counter-scale-pass")
            self.assertFalse(parsed["timing_valid"])
            wrong = "\n".join(rows).replace(
                f"actual_fnv={oracle}", "actual_fnv=0000000000000000", 1) + "\n"
            with self.assertRaisesRegex(ValueError, "oracle"):
                adapter._validate_tsvc_original_s2102_scale_stdout(
                    wrong, manifest, "s2102",
                    expected_hash=variant["expected_full_array_fnv1a64"])

    def test_s2102_scalar_iv_guest_groups_distinct_n_oracles_separately(self):
        manifest = adapter.fixed_manifest(
            "tsvc-original-s2102-scalar-iv-boundary-v1")
        identity = {"workload_id": manifest["workload_id"], "sample": 1,
                    "nonce": "s2102-boundary-guest-validation",
                    "progress_interval_seconds": 0}
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "identity.json").write_text(json.dumps(identity))
            (root / "job.status").write_text("0\n")
            (root / "collection.status").write_text("0\n")
            (root / "probe.txt").write_text("RVV probe passed\n")
            (root / "probe.sha256").write_text("a" * 64 + "  rvv-probe\n")
            (root / "cpuinfo.txt").write_text("processor : 0\n")
            (root / "uname.txt").write_text("Linux test\n")
            variants = root / "variants"
            variants.mkdir()
            for name, variant in manifest["variants"].items():
                (variants / f"{name}.status").write_text("0\n")
                (variants / f"{name}.elf.sha256").write_text(
                    variant["elf_sha256"] + "  program\n")
                oracle = variant["expected_full_array_fnv1a64"]
                rows = [
                    f"TSVC_ORIGINAL_SCALE_RESULT|kernel=s2102|sweeps={sweeps}"
                    f"|cycles={cycles}|actual_fnv={oracle}|expected_fnv={oracle}|mismatches=0"
                    for sweeps, cycles in zip((100, 200, 400), (1000, 2000, 4000))
                ]
                rows.append("TSVC_COUNTER_SCALE|kernel=s2102|sweeps=100,200,400|"
                            "cycles=1000,2000,4000|gate=pass")
                (variants / f"{name}.stdout").write_text("\n".join(rows) + "\n")

            parsed = adapter.validate_guest_result(root, identity)
            self.assertEqual(set(parsed["guest_results"]), set(manifest["variants"]))
            self.assertEqual(parsed["comparison_groups"]["s2102-N23"]["status"],
                             "counter-scale-passed")
            self.assertEqual(parsed["comparison_groups"]["s2102-N24"]["status"],
                             "counter-scale-passed")
            self.assertNotEqual(
                parsed["guest_results"]["n23-stock"]["output_hash"],
                parsed["guest_results"]["n24-stock"]["output_hash"])

    def test_original_s2102_scale_reverse_uses_exact_same_elfs_and_reverses_roles(self):
        parent = adapter.fixed_manifest("tsvc-original-s2102-scale-v1")
        reverse = adapter.fixed_manifest("tsvc-original-s2102-scale-reverse-v1")
        self.assertEqual(adapter.validate_manifest(reverse), reverse)
        self.assertEqual(list(reverse["variants"]), ["store-request0", "parent"])
        self.assertEqual(reverse["runner_contract"]["execution_order"],
                         ["store-request0", "parent"])
        for key in ("source", "build", "dimensions", "measurement", "correctness", "progress"):
            self.assertEqual(reverse[key], parent[key], key)
        self.assertEqual(reverse["variants"], {
            key: parent["variants"][key] for key in ("store-request0", "parent")})
        identity = {"workload_id": reverse["workload_id"], "sample": 2,
                    "nonce": "s2102-scale-reverse-order", "progress_interval_seconds": 0}
        runner = adapter._runner(identity)
        first = runner.index("SATURN_ROLE_BEGIN|store-request0|")
        second = runner.index("SATURN_ROLE_BEGIN|parent|")
        self.assertLess(first, second)

    def test_s2102_sample003_descriptor_is_retained_only_for_source_status(self):
        from examples.rocket_cost_model.saturn_spec.platform import validate_source_status

        admitted = "saturn-generic-c-cf3ebfc39727e1b7ccfa30a5"
        validate_source_status("?? deploy/workloads/" + admitted + ".json\n"
                               "?? deploy/workloads/" + admitted + "/README\n",
                               "sims/firesim")
        neighbor = "saturn-generic-c-cf3ebfc39727e1b7ccfa30a6"
        with self.assertRaises(ValueError):
            validate_source_status("?? deploy/workloads/" + neighbor + ".json\n"
                                   "?? deploy/workloads/" + neighbor + "/README\n",
                                   "sims/firesim")

    def test_s2102_scale_sample001_descriptor_is_retained_only_for_source_status(self):
        from examples.rocket_cost_model.saturn_spec.platform import validate_source_status

        admitted = "saturn-generic-c-f3f12c1f9e0628989e2b7723"
        validate_source_status("?? deploy/workloads/" + admitted + ".json\n"
                               "?? deploy/workloads/" + admitted + "/README\n",
                               "sims/firesim")
        neighbor = "saturn-generic-c-f3f12c1f9e0628989e2b7724"
        with self.assertRaises(ValueError):
            validate_source_status("?? deploy/workloads/" + neighbor + ".json\n"
                                   "?? deploy/workloads/" + neighbor + "/README\n",
                                   "sims/firesim")

    def test_divrem_round35_failed_sample_descriptor_is_retained_only_for_source_status(self):
        from examples.rocket_cost_model.saturn_spec.platform import validate_source_status

        failed = "saturn-generic-c-d974489a0185ba24de0be1a6"
        validate_source_status("?? deploy/workloads/" + failed + ".json\n"
                               "?? deploy/workloads/" + failed + "/README\n",
                               "sims/firesim")
        neighbor = "saturn-generic-c-d974489a0185ba24de0be1a7"
        with self.assertRaises(ValueError):
            validate_source_status("?? deploy/workloads/" + neighbor + ".json\n"
                                   "?? deploy/workloads/" + neighbor + "/README\n",
                                   "sims/firesim")

    def test_original_s2102_scale_progress_requires_all_scales_in_order(self):
        manifest = adapter.fixed_manifest("tsvc-original-s2102-scale-v1")
        identity = {"workload_id": manifest["workload_id"], "sample": 3,
                    "nonce": "s2102-scale-test", "progress_interval_seconds": 0}
        markers = [
            "SATURN_GENERIC_C_BEGIN|workload=tsvc-original-s2102-scale-v1|sample=3|nonce=s2102-scale-test",
            "SATURN_GENERIC_C_PROBE_PASS|sha=" + "a" * 64,
        ]
        phases = ["main-entry"]
        for count in (25, 50, 100):
            phases.extend((f"scale-{count}-init-complete", f"scale-{count}-kernel-start",
                           f"scale-{count}-kernel-complete", f"scale-{count}-oracle-pass"))
        phases.append("main-complete")
        for name, variant in manifest["variants"].items():
            markers.append(f"SATURN_ROLE_BEGIN|{name}|elf={variant['elf_sha256']}")
            markers.extend(f"TSVC_ORIGINAL_PROGRESS|role={variant['role']}|kernel=s2102|phase={phase}"
                           for phase in phases)
            markers.append(f"SATURN_ROLE_END|{name}|status=0")
        markers.append("SATURN_GENERIC_C_COLLECTION=0")
        uart = "\n".join(markers) + "\n"
        parsed = adapter.validate_guest_progress_markers(uart, identity, manifest)
        self.assertTrue(parsed["runner_entered"])
        self.assertEqual(list(parsed["roles"]), ["parent", "store-request0"])
        self.assertEqual(len(parsed["roles"]["parent"]["benchmark_progress"]), 14)

        reordered = list(markers)
        role_start = next(i for i, item in enumerate(reordered)
                          if item.startswith("TSVC_ORIGINAL_PROGRESS|role=parent|"))
        reordered[role_start], reordered[role_start + 1] = (
            reordered[role_start + 1], reordered[role_start])
        with self.assertRaisesRegex(ValueError, "progress is missing or out of order"):
            adapter.validate_guest_progress_markers("\n".join(reordered) + "\n",
                                                    identity, manifest)

    def test_original_portable_runner_emits_progress_on_inherited_stderr_live(self):
        identity = {
            "workload_id": "tsvc-original-s2102-store-split-v1",
            "sample": 1,
            "nonce": "fixed-test-nonce",
            "progress_interval_seconds": 0,
        }
        lines = adapter._runner(identity).splitlines()
        invocation = ("(cd /root/saturn-generic-c/work/parent && "
                      "SATURN_ROLE_NAME=parent SATURN_PROGRESS_DEVICE=/proc/self/fd/2 "
                      "exec ./program) > /root/saturn-generic-c/result/variants/parent.stdout")
        role_end = "printf 'SATURN_ROLE_END|parent|status=%s\\n' \"$status\""
        self.assertIn(invocation, lines)
        self.assertLess(lines.index(invocation), lines.index(role_end))
        self.assertNotIn("cat /root/saturn-generic-c/result/variants/parent.stderr", lines)
        self.assertNotIn("2> /root/saturn-generic-c/result/variants/parent.stderr",
                         "\n".join(lines))
        self.assertNotIn("/dev/console", "\n".join(lines))
        syntax = adapter.subprocess.run(["sh", "-n"], input="\n".join(lines) + "\n",
                                        text=True, capture_output=True, check=False)
        self.assertEqual(syntax.returncode, 0, syntax.stderr)

    def test_original_portable_s31111_manifest_and_stderr_progress_are_fixed(self):
        manifest = adapter.fixed_manifest("tsvc-original-s31111-v1")
        self.assertEqual(adapter.validate_manifest(manifest), manifest)
        self.assertEqual(manifest["dimensions"]["kernel"], "s31111")
        self.assertEqual(set(manifest["variants"]), {"scalar", "stock"})
        self.assertFalse(manifest["measurement"]["timing_valid_for_final_claim"])
        source_root = (adapter.HERE.parents[3] / "examples/rocket_cost_model/microbench"
                       / "compiler_kernels_c/tsvc_original_s31111_v1")
        support = (source_root / "support.c").read_text()
        self.assertIn("progress_fd = STDERR_FILENO", support)
        self.assertNotIn("open(", support)
        runner = adapter._runner({"workload_id": manifest["workload_id"]})
        self.assertIn("SATURN_ROLE_NAME=scalar exec ./program", runner)
        self.assertIn("SATURN_ROLE_NAME=stock exec ./program", runner)
        self.assertNotIn("SATURN_PROGRESS_DEVICE=", runner)
        self.assertIn(") > /root/saturn-generic-c/result/variants/scalar.stdout\n", runner)
        self.assertNotIn("/root/saturn-generic-c/result/variants/scalar.stderr", runner)

    def test_original_portable_s31111_stdout_validates_scalar_reference(self):
        manifest = adapter.fixed_manifest("tsvc-original-s31111-v1")
        valid = ("TSVC_ORIGINAL_RESULT|kernel=s31111|cycles=12345|"
                 "actual=0x1.03be64p+2|expected=0x1.03be64p+2|"
                 "input_fnv=c93af0ff5bce7db6|mismatches=0\n")
        parsed = adapter.validate_cycle_stdout(valid, manifest, selector="s31111")
        self.assertEqual(parsed["status"], "correct-exploratory-cycles")
        self.assertFalse(parsed["timing_valid"])
        invalid = (
            valid.replace("cycles=12345", "cycles=0"),
            valid.replace("actual=0x1.03be64p+2", "actual=nan"),
            valid.replace("input_fnv=c93af0ff5bce7db6", "input_fnv=0000000000000000"),
            valid.replace("mismatches=0", "mismatches=1"),
            valid + valid,
        )
        for text in invalid:
            with self.subTest(stdout=text):
                self.assertRaises(ValueError, adapter.validate_cycle_stdout,
                                  text, manifest, "s31111")

    def test_original_portable_s31111_progress_sequence_is_bound_to_each_role(self):
        manifest = adapter.fixed_manifest("tsvc-original-s31111-v1")
        identity = {"workload_id": manifest["workload_id"], "sample": 1,
                    "nonce": "s31111-progress", "progress_interval_seconds": 0}
        lines = [f"SATURN_GENERIC_C_BEGIN|workload={identity['workload_id']}|sample=1|nonce=s31111-progress",
                 "SATURN_GENERIC_C_PROBE_PASS|sha=" + "a" * 64]
        for name, variant in manifest["variants"].items():
            lines.append(f"SATURN_ROLE_BEGIN|{name}|elf={variant['elf_sha256']}")
            lines.extend(f"TSVC_ORIGINAL_PROGRESS|role={variant['role']}|kernel=s31111|phase={phase}"
                         for phase in manifest["progress"]["per_role_phases"])
            lines.append(f"SATURN_ROLE_END|{name}|status=0")
        lines.append("SATURN_GENERIC_C_COLLECTION=0")
        parsed = adapter.validate_guest_progress_markers("\n".join(lines), identity, manifest)
        self.assertEqual(set(parsed["roles"]), set(manifest["variants"]))
        self.assertEqual(len(parsed["roles"]["scalar"]["benchmark_progress"]), 6)
        missing = lines.copy()
        missing.remove("TSVC_ORIGINAL_PROGRESS|role=stock|kernel=s31111|phase=kernel-complete")
        with self.assertRaisesRegex(ValueError, "reduction progress sequence"):
            adapter.validate_guest_progress_markers("\n".join(missing), identity, manifest)

    def test_original_portable_s31111_role_comparison_checks_all_oracles(self):
        manifest = adapter.fixed_manifest("tsvc-original-s31111-v1")
        record = adapter.validate_cycle_stdout(
            "TSVC_ORIGINAL_RESULT|kernel=s31111|cycles=12345|"
            "actual=0x1.03be64p+2|expected=0x1.03be64p+2|"
            "input_fnv=c93af0ff5bce7db6|mismatches=0\n", manifest, "s31111")
        results = {name: dict(record) for name in manifest["variants"]}
        group = adapter._validate_tsvc_original_reduction_roles(manifest, results)
        self.assertEqual(group["roles"], ["scalar", "stock"])
        changed = dict(results)
        changed["stock"] = dict(record, actual_value=0.0)
        with self.assertRaisesRegex(ValueError, "fixed oracle"):
            adapter._validate_tsvc_original_reduction_roles(manifest, changed)


    def test_original_portable_tsvc_batch_is_fixed_and_validates_each_kernel_role(self):
        manifest = adapter.fixed_manifest("tsvc-original-portable-batch-v1")
        self.assertEqual(adapter.validate_manifest(manifest), manifest)
        self.assertEqual(list(manifest["dimensions"]["kernels"]),
                         ["s000", "s111", "s112"])
        self.assertEqual(len(manifest["variants"]), 7)
        self.assertEqual(manifest["correctness"]["role_sets"], {
            "s000": ["scalar", "stock"],
            "s111": ["scalar", "stock"],
            "s112": ["scalar", "stock", "saturn"],
        })
        for kernel, contract in manifest["source"]["source_contracts"].items():
            source_dir = (adapter.HERE.parents[3] / "examples/rocket_cost_model/microbench"
                          / f"compiler_kernels_c/tsvc_original_{kernel}_v1")
            source = (source_dir / contract["source"]["source_files"]["kernel"]).read_text()
            self.assertNotIn("riscv_vector.h", source)
            self.assertNotIn("__riscv_", source)

        guest = Path(tempfile.mkdtemp())
        try:
            (guest / "variants").mkdir()
            identity = {"workload_id": manifest["workload_id"], "sample": 3,
                        "nonce": "original-portable-batch", "progress_interval_seconds": 0}
            (guest / "identity.json").write_text(json.dumps(identity))
            (guest / "job.status").write_text("0\n")
            (guest / "collection.status").write_text("0\n")
            (guest / "probe.sha256").write_text("a" * 64 + "  /root/rvv-probe\n")
            (guest / "probe.txt").write_text("RVV_GATE_PASS\n")
            (guest / "cpuinfo.txt").write_text("processor : 0\nisa : rv64imafdcv\n")
            (guest / "uname.txt").write_text("Linux test\n")
            marker_lines = [
                f"SATURN_GENERIC_C_BEGIN|workload={identity['workload_id']}|sample=3|nonce={identity['nonce']}",
                "SATURN_GENERIC_C_PROBE_PASS|sha=" + "a" * 64,
            ]
            for name, variant in manifest["variants"].items():
                kernel = variant["kernel"]
                output = manifest["correctness"]["full_array_fnv1a64_by_kernel"][kernel]
                text = (f"TSVC_ORIGINAL_RESULT|kernel={kernel}|cycles=1000"
                        f"|actual_fnv={output}|expected_fnv={output}|mismatches=0\n")
                result_dir = guest / "variants"
                (result_dir / f"{name}.status").write_text("0\n")
                (result_dir / f"{name}.elf.sha256").write_text(
                    variant["elf_sha256"] + "  program\n")
                (result_dir / f"{name}.stdout").write_text(text)
                marker_lines.append(f"SATURN_ROLE_BEGIN|{name}|elf={variant['elf_sha256']}")
                marker_lines.extend(
                    f"TSVC_ORIGINAL_PROGRESS|role={variant['role']}|kernel={kernel}|phase={phase}"
                    for phase in manifest["progress"]["per_variant_phases"])
                marker_lines.append(f"SATURN_ROLE_END|{name}|status=0")
            marker_lines.append("SATURN_GENERIC_C_COLLECTION=0")
            parsed_progress = adapter.validate_guest_progress_markers(
                "\n".join(marker_lines), identity, manifest)
            self.assertEqual(set(parsed_progress["roles"]), set(manifest["variants"]))
            result = adapter.validate_guest_result(guest, identity)
            self.assertEqual(set(result["comparison_groups"]), {"s000", "s111", "s112"})
            self.assertTrue(all(not group["timing_valid"]
                                for group in result["comparison_groups"].values()))
            bad = (guest / "variants/s111_stock.stdout").read_text().replace(
                "mismatches=0", "mismatches=1")
            (guest / "variants/s111_stock.stdout").write_text(bad)
            with self.assertRaisesRegex(ValueError, "oracle"):
                adapter.validate_guest_result(guest, identity)

            script = adapter._runner({"workload_id": manifest["workload_id"],
                                      "sample": 3, "nonce": identity["nonce"]})
            syntax = adapter.subprocess.run(["sh", "-n"], input=script, text=True,
                                            capture_output=True, check=False)
            self.assertEqual(syntax.returncode, 0, syntax.stderr)
            self.assertTrue(all(f"bundle/{variant['path']}" in script
                                for variant in manifest["variants"].values()))
            self.assertIn("SATURN_PROGRESS_PROBE|device=/dev/console", script)
            self.assertIn("SATURN_PROGRESS_CHANNEL|configured=/proc/self/fd/2", script)
            self.assertIn("SATURN_PROGRESS_DEVICE=/proc/self/fd/2", script)
            self.assertNotIn("cat /root/saturn-generic-c/result/variants/s000_scalar.stderr",
                             script)
            self.assertNotIn("2> /root/saturn-generic-c/result/variants/s000_scalar.stderr",
                             script)
        finally:
            import shutil
            shutil.rmtree(guest)

    def test_original_portable_tsvc_s112_progress_and_runner_are_kernel_bound(self):
        manifest = adapter.fixed_manifest("tsvc-original-s112-v1")
        identity = {"workload_id": manifest["workload_id"], "sample": 2,
                    "nonce": "original-s112-progress", "progress_interval_seconds": 0}
        lines = [f"SATURN_GENERIC_C_BEGIN|workload={identity['workload_id']}|sample=2|nonce=original-s112-progress",
                 "SATURN_GENERIC_C_PROBE_PASS|sha=" + "c" * 64]
        phases = manifest["progress"]["per_role_phases"]
        for name, variant in manifest["variants"].items():
            lines.append(f"SATURN_ROLE_BEGIN|{name}|elf={variant['elf_sha256']}")
            lines.extend(f"TSVC_ORIGINAL_PROGRESS|role={variant['role']}|kernel=s112|phase={phase}"
                         for phase in phases)
            lines.append(f"SATURN_ROLE_END|{name}|status=0")
        lines.append("SATURN_GENERIC_C_COLLECTION=0")
        parsed = adapter.validate_guest_progress_markers("\n".join(lines), identity, manifest)
        self.assertEqual(set(parsed["roles"]), {"scalar", "stock", "saturn"})
        malformed = lines.copy()
        i = malformed.index("TSVC_ORIGINAL_PROGRESS|role=stock|kernel=s112|phase=kernel-start")
        malformed[i] = malformed[i].replace("kernel=s112", "kernel=s111")
        with self.assertRaisesRegex(ValueError, "progress sequence"):
            adapter.validate_guest_progress_markers("\n".join(malformed), identity, manifest)
        script = adapter._runner({"workload_id": manifest["workload_id"],
                                  "sample": 2, "nonce": "original-s112-runner"})
        result = adapter.subprocess.run(["sh", "-n"], input=script, text=True,
                                        capture_output=True, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("SATURN_ROLE_NAME=scalar SATURN_PROGRESS_DEVICE=/proc/self/fd/2 exec ./program",
                      script)

    def test_original_portable_tsvc_s111_progress_and_runner_are_kernel_bound(self):
        manifest = adapter.fixed_manifest("tsvc-original-s111-v1")
        identity = {"workload_id": manifest["workload_id"], "sample": 2,
                    "nonce": "original-s111-progress", "progress_interval_seconds": 0}
        lines = [f"SATURN_GENERIC_C_BEGIN|workload={identity['workload_id']}|sample=2|nonce=original-s111-progress",
                 "SATURN_GENERIC_C_PROBE_PASS|sha=" + "c" * 64]
        phases = manifest["progress"]["per_role_phases"]
        for name, variant in manifest["variants"].items():
            lines.append(f"SATURN_ROLE_BEGIN|{name}|elf={variant['elf_sha256']}")
            lines.extend(f"TSVC_ORIGINAL_PROGRESS|role={variant['role']}|kernel=s111|phase={phase}"
                         for phase in phases)
            lines.append(f"SATURN_ROLE_END|{name}|status=0")
        lines.append("SATURN_GENERIC_C_COLLECTION=0")
        parsed = adapter.validate_guest_progress_markers("\n".join(lines), identity, manifest)
        self.assertEqual(set(parsed["roles"]), {"scalar", "stock"})
        self.assertEqual(len(parsed["roles"]["scalar"]["benchmark_progress"]), len(phases))
        malformed = lines.copy()
        i = malformed.index("TSVC_ORIGINAL_PROGRESS|role=stock|kernel=s111|phase=kernel-start")
        malformed[i] = malformed[i].replace("kernel=s111", "kernel=s000")
        with self.assertRaisesRegex(ValueError, "progress sequence"):
            adapter.validate_guest_progress_markers("\n".join(malformed), identity, manifest)
        script = adapter._runner({"workload_id": manifest["workload_id"],
                                  "sample": 2, "nonce": "original-s111-runner"})
        result = adapter.subprocess.run(["sh", "-n"], input=script, text=True,
                                        capture_output=True, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("SATURN_ROLE_NAME=scalar SATURN_PROGRESS_DEVICE=/proc/self/fd/2 exec ./program",
                      script)

    def test_original_portable_tsvc_progress_is_exact_and_role_bound(self):
        manifest = adapter.fixed_manifest("tsvc-original-s000-v1")
        identity = {"workload_id": manifest["workload_id"], "sample": 4,
                    "nonce": "original-s000-progress", "progress_interval_seconds": 0}
        lines = [f"SATURN_GENERIC_C_BEGIN|workload={identity['workload_id']}|sample=4|nonce=original-s000-progress",
                 "SATURN_GENERIC_C_PROBE_PASS|sha=" + "b" * 64]
        phases = manifest["progress"]["per_role_phases"]
        for name, variant in manifest["variants"].items():
            lines.append(f"SATURN_ROLE_BEGIN|{name}|elf={variant['elf_sha256']}")
            lines.extend(f"TSVC_ORIGINAL_PROGRESS|role={variant['role']}|kernel=s000|phase={phase}"
                         for phase in phases)
            lines.append(f"SATURN_ROLE_END|{name}|status=0")
        lines.append("SATURN_GENERIC_C_COLLECTION=0")
        parsed = adapter.validate_guest_progress_markers("\n".join(lines), identity, manifest)
        self.assertEqual(set(parsed["roles"]), set(manifest["variants"]))
        self.assertEqual(len(parsed["roles"]["scalar"]["benchmark_progress"]), len(phases))
        missing = lines.copy()
        missing.remove("TSVC_ORIGINAL_PROGRESS|role=stock|kernel=s000|phase=kernel-complete")
        with self.assertRaisesRegex(ValueError, "progress sequence"):
            adapter.validate_guest_progress_markers("\n".join(missing), identity, manifest)
        misbound = lines.copy()
        index = misbound.index("TSVC_ORIGINAL_PROGRESS|role=stock|kernel=s000|phase=main-entry")
        misbound[index] = "TSVC_ORIGINAL_PROGRESS|role=scalar|kernel=s000|phase=main-entry"
        with self.assertRaisesRegex(ValueError, "progress sequence"):
            adapter.validate_guest_progress_markers("\n".join(misbound), identity, manifest)

    def test_original_portable_s2102_progress_uses_fixed_role_sequence(self):
        manifest = adapter.fixed_manifest("tsvc-original-s2102-v1")
        identity = {"workload_id": manifest["workload_id"], "sample": 3,
                    "nonce": "s2102-stderr-progress", "progress_interval_seconds": 0}
        lines = [f"SATURN_GENERIC_C_BEGIN|workload={identity['workload_id']}|sample=3|nonce=s2102-stderr-progress",
                 "SATURN_GENERIC_C_PROBE_PASS|sha=" + "c" * 64]
        phases = manifest["progress"]["per_role_phases"]
        for name, variant in manifest["variants"].items():
            lines.append(f"SATURN_ROLE_BEGIN|{name}|elf={variant['elf_sha256']}")
            lines.extend(f"TSVC_ORIGINAL_PROGRESS|role={variant['role']}|kernel=s2102|phase={phase}"
                         for phase in phases)
            lines.append(f"SATURN_ROLE_END|{name}|status=0")
        lines.extend(("SATURN_GENERIC_C_COLLECTION=0",))
        parsed = adapter.validate_guest_progress_markers("\n".join(lines), identity, manifest)
        self.assertEqual(set(parsed["roles"]), set(manifest["variants"]))
        self.assertEqual(len(parsed["roles"]["scalar"]["benchmark_progress"]), len(phases))

    def test_original_portable_tsvc_runner_exports_role_progress(self):
        manifest = adapter.fixed_manifest("tsvc-original-s000-v1")
        script = adapter._runner({"workload_id": manifest["workload_id"],
                                  "sample": 2, "nonce": "original-s000-runner"})
        result = adapter.subprocess.run(["sh", "-n"], input=script, text=True,
                                        capture_output=True, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("SATURN_ROLE_NAME=scalar SATURN_PROGRESS_DEVICE=/proc/self/fd/2 exec ./program",
                      script)

    def test_arithmetic_boundary_stdout_is_complete_and_ordered(self):
        manifest = adapter.fixed_manifest("arithmetic-autovec-boundary-cycle-v2")
        parsed = adapter.validate_cycle_stdout(self.valid_arithmetic_boundary_stdout(), manifest)
        self.assertEqual(parsed["row_count"], 35)
        self.assertTrue(parsed["raw_cycles_primary"])
        self.assertTrue(parsed["adjusted_cycles_diagnostic_only"])
        lines = self.valid_arithmetic_boundary_stdout().splitlines()
        lines.pop()
        with self.assertRaisesRegex(ValueError, "row count"):
            adapter.validate_cycle_stdout("\n".join(lines), manifest)

    def test_comprehensive_v2_mixed_stdout_requires_full_oracle_and_timing_matrix(self):
        manifest = adapter.fixed_manifest("comprehensive-v2-mixed-cycle-v1")
        parsed = adapter.validate_cycle_stdout(
            self.valid_comprehensive_v2_stdout(), manifest, selector="v2_primary")
        self.assertTrue(parsed["correctness_passed"])
        self.assertTrue(parsed["timing_valid"])
        self.assertEqual(parsed["row_count"], 30)
        self.assertFalse(parsed["hardware_cycle_semantics_verified"])
        malformed = self.valid_comprehensive_v2_stdout().replace(
            "fp32_div_n257,0,0,32,10000,500,9500",
            "fp32_div_n257,0,1,32,10000,500,9500")
        with self.assertRaisesRegex(ValueError, "fixed order"):
            adapter.validate_cycle_stdout(malformed, manifest, selector="v2_primary")
        with self.assertRaisesRegex(ValueError, "misattributed"):
            adapter.validate_cycle_stdout(
                self.valid_comprehensive_v2_stdout("v2_store4"), manifest,
                selector="v2_primary")

    def test_comprehensive_v2_counter_gate_failure_keeps_correctness_only(self):
        manifest = adapter.fixed_manifest("comprehensive-v2-mixed-cycle-v1")
        checksum = manifest["correctness"]["expected_checksum"]
        text = "\n".join((
            f"V2_MIXED_RESULT|status=pass|role=stock|checksum={checksum}",
            "COUNTER_SCALE|iterations=8192,16384,32768|cycles=100000,110000,120000|"
            "checksum=c83e83457bbb8d3d,f42ac9560e99a0ae,d5ba667db978d09c",
            "COUNTER_SCALE_SUMMARY|ratio2=1.100000|ratio4=1.200000|status=fail",
            "COUNTER_GATE|fail|timing=not-run",
            f"V2_MIXED_POST_ORACLE|status=pass|checksum={checksum}",
        )) + "\n"
        parsed = adapter.validate_cycle_stdout(text, manifest, selector="stock")
        self.assertTrue(parsed["correctness_passed"])
        self.assertFalse(parsed["timing_valid"])
        self.assertEqual(parsed["rows"], [])
        with self.assertRaisesRegex(ValueError, "suppress"):
            adapter.validate_cycle_stdout(text + "kernel,trial\n", manifest,
                                          selector="stock")

    def test_s114_bounded_stdout_validates_correctness_and_raw_rows(self):
        manifest = adapter.fixed_manifest("s114-bounded-cycle-v1")
        parsed = adapter.validate_cycle_stdout(self.valid_s114_bounded_stdout(), manifest)
        self.assertTrue(parsed["timing_valid"])
        self.assertEqual(parsed["row_count"], 15)
        self.assertTrue(parsed["correctness_passed"])
        self.assertFalse(parsed["hardware_cycle_semantics_verified"])
        lines = self.valid_s114_bounded_stdout().splitlines()
        lines[5], lines[6] = lines[6], lines[5]
        with self.assertRaisesRegex(ValueError, "kernel-start"):
            adapter.validate_cycle_stdout("\n".join(lines), manifest)

    def test_s114_bounded_counter_gate_failure_preserves_correctness_only(self):
        manifest = adapter.fixed_manifest("s114-bounded-cycle-v1")
        text = self.valid_s114_bounded_stdout((0, 0))
        parsed = adapter.validate_cycle_stdout(text, manifest)
        self.assertFalse(parsed["timing_valid"])
        self.assertTrue(parsed["correctness_passed"])
        self.assertEqual(parsed["row_count"], 15)
        self.assertTrue(all("cycles" not in row for row in parsed["rows"]))
        with self.assertRaisesRegex(ValueError, "correctness result"):
            adapter.validate_cycle_stdout(text.replace(
                "SATURN_S114_PROGRESS|phase=kernel-start|n=16|trial=0",
                "SATURN_S114_PROGRESS|phase=kernel-start|n=16|trial=0\n"
                "SATURN_S114_BOUNDED_CYCLE|n=16|trial=0|repetitions=128|cycles=10"),
                manifest)

    def test_s114_bounded_guest_progress_is_role_and_case_bound(self):
        manifest = adapter.fixed_manifest("s114-bounded-cycle-v1")
        identity = {"workload_id": manifest["workload_id"], "sample": 3,
                    "nonce": "progress-test", "progress_interval_seconds": 0}
        lines = [f"SATURN_GENERIC_C_BEGIN|workload={identity['workload_id']}|sample=3|nonce=progress-test",
                 "SATURN_GENERIC_C_PROBE_PASS|sha=" + "b" * 64]
        checksum = "0000000000000000"
        for name, variant in manifest["variants"].items():
            lines.append(f"SATURN_ROLE_BEGIN|{name}|elf={variant['elf_sha256']}")
            def marker(phase, n=0, trial=0, value="0000000000000000"):
                return (f"SATURN_S114_GUEST_PROGRESS|role={name}|phase={phase}|n={n}"
                        f"|trial={trial}|checksum={value}")
            lines.extend([marker("main-entry"), marker("counter-gate-pass")])
            for n in manifest["measurement"]["outer_limits"]:
                for trial in range(manifest["measurement"]["trials"]):
                    value = f"{n:04x}{trial:04x}" + "a" * 8
                    checksum = value
                    lines.extend([marker("kernel-start", n, trial),
                                  marker("kernel-complete", n, trial, value)])
            lines.append(f"SATURN_ROLE_END|{name}|status=0")
        lines.append("SATURN_GENERIC_C_COLLECTION=0")
        parsed = adapter.validate_guest_progress_markers("\n".join(lines), identity, manifest)
        self.assertEqual(len(parsed["roles"]), 4)
        self.assertEqual(len(parsed["roles"]["stock"]["benchmark_progress"]), 32)
        lines.remove(marker("kernel-start", 16, 0))
        with self.assertRaisesRegex(ValueError, "progress"):
            adapter.validate_guest_progress_markers("\n".join(lines), identity, manifest)

    def test_s114_bounded_runner_binds_console_progress_to_role(self):
        manifest = adapter.fixed_manifest("s114-bounded-cycle-v1")
        script = adapter._runner({"workload_id": manifest["workload_id"],
                                  "sample": 1, "nonce": "runner-test"})
        checked = adapter.subprocess.run(["sh", "-n"], input=script, text=True,
                                         capture_output=True, check=False)
        self.assertEqual(checked.returncode, 0, checked.stderr)
        self.assertIn("SATURN_ROLE_NAME=scalar exec ./program", script)

    def test_s114_isolation_contract_is_correctness_only_and_fixed(self):
        manifest = adapter.fixed_manifest("s114-sequence-isolation-v1")
        self.assertEqual(adapter.validate_manifest(manifest), manifest)
        self.assertFalse(manifest["measurement"]["performance_claim_allowed"])
        self.assertEqual(manifest["measurement"]["timing_rows"], 0)
        protocol = manifest["correctness"]["stdout_protocol"]
        passed = [protocol["main_entry"]]
        failed = [protocol["main_entry"]]
        for case in manifest["correctness"]["case_names"]:
            passed.append(protocol["case_line"].format(case=case, pass_or_fail="pass"))
            failed.append(protocol["case_line"].format(
                case=case, pass_or_fail="fail" if case == "strided-copy" else "pass"))
        passed.append(protocol["final_line"].format(count=0))
        failed.append(protocol["final_line"].format(count=1))
        parsed = adapter.validate_cycle_stdout(
            "\n".join(passed), manifest)
        self.assertTrue(parsed["correctness_passed"])
        self.assertFalse(parsed["timing_valid"])
        self.assertEqual(parsed["rows"], [])
        self.assertEqual(parsed["row_count"], 0)
        failed_parsed = adapter.validate_cycle_stdout("\n".join(failed), manifest)
        self.assertFalse(failed_parsed["correctness_passed"])
        self.assertEqual(failed_parsed["failed_cases"], 1)
        self.assertEqual(failed_parsed["case_results"][0]["status"], "fail")
        self.assertFalse(failed_parsed["timing_valid"])
        self.assertEqual(failed_parsed["rows"], [])
        with self.assertRaisesRegex(ValueError, "complete fixed case set"):
            adapter.validate_cycle_stdout("\n".join(passed[:-2]), manifest)
        invalid_count = failed[:-1] + [protocol["final_line"].format(count=0)]
        with self.assertRaisesRegex(ValueError, "failure count"):
            adapter.validate_cycle_stdout("\n".join(invalid_count), manifest)
        with self.assertRaisesRegex(ValueError, "fixed"):
            adapter.validate_manifest(dict(manifest, measurement=dict(
                manifest["measurement"], timing_rows=1)))

    def test_s114_isolation_uart_binds_every_case_to_guest_progress(self):
        manifest = adapter.fixed_manifest("s114-sequence-isolation-v1")
        identity = {"workload_id": manifest["workload_id"], "sample": 1,
                    "nonce": "isolation-test", "progress_interval_seconds": 0}
        role, variant = next(iter(manifest["variants"].items()))
        lines = [
            f"SATURN_GENERIC_C_BEGIN|workload={identity['workload_id']}|sample=1|nonce=isolation-test",
            "SATURN_GENERIC_C_PROBE_PASS|sha=" + "b" * 64,
            f"SATURN_ROLE_BEGIN|{role}|elf={variant['elf_sha256']}",
            "SATURN_S114_ISOLATE|phase=main-entry",
        ]
        expected_cases = manifest["correctness"]["case_names"]
        for case in expected_cases:
            status = "fail" if case == "strided-copy" else "pass"
            lines.extend([f"SATURN_S114_ISOLATE|case={case}|status=start",
                          f"SATURN_S114_ISOLATE|case={case}|status={status}"])
        lines.extend(["SATURN_S114_ISOLATE|result=complete|failed_cases=1",
                      f"SATURN_ROLE_END|{role}|status=0",
                      "SATURN_GENERIC_C_COLLECTION=0"])
        result = adapter.validate_guest_progress_markers("\n".join(lines), identity, manifest)
        self.assertEqual(len(result["roles"][role]["benchmark_progress"]), 14)
        self.assertEqual(result["roles"][role]["benchmark_progress"][-1],
                         {"case": "all", "status": "complete", "failed_cases": 1})
        reordered = list(lines)
        start = reordered.index("SATURN_S114_ISOLATE|case=contiguous-copy|status=start")
        reordered[start], reordered[start + 1] = reordered[start + 1], reordered[start]
        with self.assertRaisesRegex(ValueError, "case-start"):
            adapter.validate_guest_progress_markers("\n".join(reordered), identity, manifest)
        truncated = lines[:-3] + lines[-2:]
        with self.assertRaisesRegex(ValueError, "completion marker"):
            adapter.validate_guest_progress_markers("\n".join(truncated), identity, manifest)

    def test_s114_isolation_runner_uses_exact_single_role_without_timing(self):
        manifest = adapter.fixed_manifest("s114-sequence-isolation-v1")
        script = adapter._runner({"workload_id": manifest["workload_id"],
                                  "sample": 1, "nonce": "isolation-runner"})
        checked = adapter.subprocess.run(["sh", "-n"], input=script, text=True,
                                         capture_output=True, check=False)
        self.assertEqual(checked.returncode, 0, checked.stderr)
        self.assertIn("SATURN_ROLE_BEGIN|s114-isolation", script)
        self.assertNotIn("SATURN_ROLE_NAME=", script)

    def test_s114_tail_sweep_is_complete_correctness_only_protocol(self):
        manifest = adapter.fixed_manifest("s114-tail-sweep-v1")
        self.assertEqual(adapter.validate_manifest(manifest), manifest)
        self.assertFalse(manifest["measurement"]["performance_claim_allowed"])
        protocol = manifest["correctness"]["stdout_protocol"]
        counts = manifest["correctness"]["outer_counts"]
        lines = [protocol["main_entry"]]
        for count in counts:
            lines.extend([protocol["start_line"].format(outer=count),
                          protocol["case_line"].format(
                              outer=count, pass_or_fail="pass")])
        lines.append(protocol["final_line"].format(count=0))
        parsed = adapter.validate_cycle_stdout("\n".join(lines), manifest)
        self.assertTrue(parsed["correctness_passed"])
        self.assertFalse(parsed["timing_valid"])
        self.assertEqual(parsed["row_count"], 0)
        self.assertEqual(len(parsed["case_results"]), len(counts))
        failed = list(lines)
        failed[4] = protocol["case_line"].format(outer=41, pass_or_fail="fail")
        failed[-1] = protocol["final_line"].format(count=1)
        failed_parsed = adapter.validate_cycle_stdout("\n".join(failed), manifest)
        self.assertFalse(failed_parsed["correctness_passed"])
        self.assertEqual(failed_parsed["failed_cases"], 1)
        with self.assertRaisesRegex(ValueError, "complete fixed case set"):
            adapter.validate_cycle_stdout("\n".join(lines[:-2]), manifest)
        reordered = list(lines)
        reordered[1], reordered[3] = reordered[3], reordered[1]
        with self.assertRaisesRegex(ValueError, "fixed order"):
            adapter.validate_cycle_stdout("\n".join(reordered), manifest)

    def test_s114_tail_sweep_uart_records_every_guest_case(self):
        manifest = adapter.fixed_manifest("s114-tail-sweep-v1")
        identity = {"workload_id": manifest["workload_id"], "sample": 1,
                    "nonce": "tail-sweep-test", "progress_interval_seconds": 0}
        role, variant = next(iter(manifest["variants"].items()))
        lines = [
            f"SATURN_GENERIC_C_BEGIN|workload={identity['workload_id']}|sample=1|nonce=tail-sweep-test",
            "SATURN_GENERIC_C_PROBE_PASS|sha=" + "c" * 64,
            f"SATURN_ROLE_BEGIN|{role}|elf={variant['elf_sha256']}",
            "SATURN_S114_TAIL|phase=main-entry",
        ]
        for count in manifest["correctness"]["outer_counts"]:
            lines.extend([f"SATURN_S114_TAIL|outer={count}|start",
                          f"SATURN_S114_TAIL|outer={count}|status=pass"])
        lines.extend(["SATURN_S114_TAIL|result=complete|failed=0",
                      f"SATURN_ROLE_END|{role}|status=0",
                      "SATURN_GENERIC_C_COLLECTION=0"])
        result = adapter.validate_guest_progress_markers("\n".join(lines), identity, manifest)
        self.assertEqual(len(result["roles"][role]["benchmark_progress"]), 34)
        self.assertEqual(result["roles"][role]["benchmark_progress"][-1],
                         {"phase": "complete", "failed_cases": 0})
        reordered = list(lines)
        start = reordered.index("SATURN_S114_TAIL|outer=41|start")
        reordered[start], reordered[start + 1] = reordered[start + 1], reordered[start]
        with self.assertRaisesRegex(ValueError, "case-start"):
            adapter.validate_guest_progress_markers("\n".join(reordered), identity, manifest)

    def test_s114_tail_sweep_v2_binds_failure_boundary_and_qemu_contract(self):
        manifest = adapter.fixed_manifest("s114-tail-sweep-v2")
        self.assertEqual(adapter.validate_manifest(manifest), manifest)
        self.assertEqual(manifest["correctness"]["outer_counts"], list(range(56, 64)))
        source = adapter.HERE.parents[3] / manifest["source"]["kernel_source"]
        self.assertEqual(adapter.sha256(source), manifest["source"]["kernel_sha256"])
        protocol = manifest["correctness"]["stdout_protocol"]
        lines = [protocol["main_entry"]]
        for count in manifest["correctness"]["outer_counts"]:
            lines.extend([protocol["start_line"].format(outer=count),
                          protocol["case_line"].format(outer=count, pass_or_fail="pass")])
        lines.append(protocol["final_line"].format(count=0))
        parsed = adapter.validate_cycle_stdout("\n".join(lines), manifest)
        self.assertTrue(parsed["correctness_passed"])
        self.assertFalse(parsed["timing_valid"])
        self.assertEqual(parsed["row_count"], 0)
        identity = {"workload_id": "s114-tail-sweep-v2", "sample": 1,
                    "nonce": "tail-v2", "progress_interval_seconds": 0}
        role, variant = next(iter(manifest["variants"].items()))
        markers = [
            f"SATURN_GENERIC_C_BEGIN|workload={identity['workload_id']}|sample=1|nonce=tail-v2",
            "SATURN_GENERIC_C_PROBE_PASS|sha=" + "c" * 64,
            f"SATURN_ROLE_BEGIN|{role}|elf={variant['elf_sha256']}",
            protocol["main_entry"],
        ]
        for count in manifest["correctness"]["outer_counts"]:
            markers.extend([protocol["start_line"].format(outer=count),
                            protocol["case_line"].format(outer=count, pass_or_fail="pass")])
        markers.extend([protocol["final_line"].format(count=0),
                        f"SATURN_ROLE_END|{role}|status=0", "SATURN_GENERIC_C_COLLECTION=0"])
        progress = adapter.validate_guest_progress_markers("\n".join(markers), identity, manifest)
        self.assertEqual(len(progress["roles"][role]["benchmark_progress"]), 18)

    def test_s114_tail_sweep_v3_binds_long_stride_partial_tail_intersection(self):
        manifest = adapter.fixed_manifest("s114-tail-sweep-v3")
        self.assertEqual(adapter.validate_manifest(manifest), manifest)
        self.assertEqual(manifest["correctness"]["outer_counts"], list(range(40, 48)))
        self.assertEqual(manifest["source"]["stride_bytes"], 1024)
        source = adapter.HERE.parents[3] / manifest["source"]["kernel_source"]
        self.assertEqual(adapter.sha256(source), manifest["source"]["kernel_sha256"])
        protocol = manifest["correctness"]["stdout_protocol"]
        lines = [protocol["main_entry"]]
        for count in manifest["correctness"]["outer_counts"]:
            lines.extend([protocol["start_line"].format(outer=count),
                          protocol["case_line"].format(outer=count, pass_or_fail="pass")])
        lines.append(protocol["final_line"].format(count=0))
        parsed = adapter.validate_cycle_stdout("\n".join(lines), manifest)
        self.assertTrue(parsed["correctness_passed"])
        self.assertFalse(parsed["timing_valid"])
        self.assertEqual(parsed["row_count"], 0)
        self.assertEqual([item["outer"] for item in parsed["case_results"]], list(range(40, 48)))
        identity = {"workload_id": "s114-tail-sweep-v3", "sample": 1,
                    "nonce": "tail-v3", "progress_interval_seconds": 0}
        role, variant = next(iter(manifest["variants"].items()))
        markers = [
            f"SATURN_GENERIC_C_BEGIN|workload={identity['workload_id']}|sample=1|nonce=tail-v3",
            "SATURN_GENERIC_C_PROBE_PASS|sha=" + "c" * 64,
            f"SATURN_ROLE_BEGIN|{role}|elf={variant['elf_sha256']}",
            protocol["main_entry"],
        ]
        for count in manifest["correctness"]["outer_counts"]:
            markers.extend([protocol["start_line"].format(outer=count),
                            protocol["case_line"].format(outer=count, pass_or_fail="pass")])
        markers.extend([protocol["final_line"].format(count=0),
                        f"SATURN_ROLE_END|{role}|status=0", "SATURN_GENERIC_C_COLLECTION=0"])
        progress = adapter.validate_guest_progress_markers("\n".join(markers), identity, manifest)
        self.assertEqual(len(progress["roles"][role]["benchmark_progress"]), 18)
        malformed = list(lines)
        malformed[2] = malformed[2].replace("status=pass", "status=unknown")
        with self.assertRaisesRegex(ValueError, "malformed or out of order"):
            adapter.validate_cycle_stdout("\n".join(malformed), manifest)

    def valid_integer_divrem_stdout(self, manifest=None):
        manifest = manifest or adapter.fixed_manifest("integer-divrem-cost-sensitivity-v1")
        out = io.StringIO()
        out.write("\n".join(manifest["correctness"]["prefix_lines"]) + "\n")
        writer = csv.writer(out, lineterminator="\n")
        kernels = manifest["measurement"]["kernels"]
        calls = manifest["measurement"]["calls_per_sample"]
        for sample in range(manifest["measurement"]["trials_per_kernel"]):
            for offset in range(len(kernels)):
                index = (offset + sample) % len(kernels)
                raw, control = 10000 + sample + index, 500
                writer.writerow([kernels[index], sample, (sample + index) & 1,
                                 calls, raw, control, raw - control])
        out.write("POST_ORACLE|pass\n")
        return out.getvalue()

    def test_integer_divrem_fixed_contract_and_stdout(self):
        manifest = adapter.fixed_manifest("integer-divrem-cost-sensitivity-v1")
        self.assertEqual(adapter.validate_manifest(manifest), manifest)
        self.assertEqual(set(manifest["variants"]),
                         {"scalar-control", "parent", "issue4", "element2", "element3"})
        parsed = adapter.validate_cycle_stdout(self.valid_integer_divrem_stdout(), manifest)
        self.assertEqual(parsed["row_count"], 40)
        self.assertTrue(parsed["raw_cycles_primary"])
        self.assertTrue(parsed["adjusted_cycles_diagnostic_only"])
        for malformed in (
                self.valid_integer_divrem_stdout().replace("POST_ORACLE|pass\n", ""),
                self.valid_integer_divrem_stdout().replace(
                    "u32_div_single,0,0,512", "wrong_kernel,0,0,512", 1),
                self.valid_integer_divrem_stdout().replace(
                    "10000,500,9500", "0,500,-500", 1)):
            with self.subTest(malformed=malformed[-60:]), self.assertRaises(ValueError):
                adapter.validate_cycle_stdout(malformed, manifest)
        runner = adapter._runner({"workload_id": "integer-divrem-cost-sensitivity-v1"})
        self.assertEqual(runner.count("./program"), len(manifest["variants"]))

    def valid_integer_divrem_v2_stdout(self, manifest, selector):
        variant = manifest["variants"][selector]
        n = variant["trip_count"]
        measurement = manifest["measurement"]
        correctness = manifest["correctness"]
        out = io.StringIO()
        out.write(correctness["initial_stdout_by_trip_count"][str(n)] + "\n")
        out.write("COUNTER_SCALE|iterations=16384,32768|cycles=100000,200000"
                  "|checksum=0599ae09c814983f,af4a122d254e2fc6|pass\n")
        out.write(f"PASS integer-divrem-cycle-v2,N={n}\n")
        columns = measurement["csv_columns"]
        out.write(",".join(columns) + "\n")
        writer = csv.writer(out, lineterminator="\n")
        kernels = measurement["kernels"]
        calls = variant["calls_per_sample"]
        for mode_index, mode in enumerate(measurement["modes"]):
            checksum = correctness["mode_checksums_by_trip_count"][str(n)][mode]
            out.write(f"MODE_ORACLE|{mode}|pass|checksum={checksum}\n")
            for sample in range(measurement["trials_per_kernel_per_mode"]):
                for offset in range(len(kernels)):
                    index = (offset + sample) % len(kernels)
                    order = (sample + index + mode_index) & 1
                    raw, control = 10000 + sample + index, 500
                    writer.writerow([mode, kernels[index], sample, order, calls,
                                     raw, control, raw - control])
            out.write(f"MODE_POST_ORACLE|{mode}|pass|checksum={checksum}\n")
        out.write("POST_ORACLE|pass\n")
        return out.getvalue()

    def test_integer_divrem_v2_fixed_contract_and_stdout(self):
        manifest = adapter.fixed_manifest("integer-divrem-cost-sensitivity-v2")
        self.assertEqual(adapter.validate_manifest(manifest), manifest)
        self.assertEqual(len(manifest["variants"]), 10)
        for selector in manifest["variants"]:
            with self.subTest(selector=selector):
                text = self.valid_integer_divrem_v2_stdout(manifest, selector)
                parsed = adapter.validate_cycle_stdout(text, manifest, selector)
                self.assertEqual(parsed["row_count"], 80)
                self.assertTrue(parsed["raw_cycles_primary"])
                self.assertTrue(parsed["counter_scale"]["status"] == "pass")
        failed_scale = (
            "COUNTER_SCALE|iterations=16384,32768|cycles=100000,100000"
            "|checksum=0599ae09c814983f,af4a122d254e2fc6|fail")
        failed_counter_transcript = "\n".join([
            manifest["correctness"]["initial_stdout_by_trip_count"]["8"],
            failed_scale,
            "MODE_PRECHECK|small|pass",
            "MODE_PRECHECK|full-width|pass",
            "COUNTER_GATE|fail|timing=not-run",
            "POST_ORACLE|pass",
        ]) + "\n"
        rejected = adapter.validate_cycle_stdout(
            failed_counter_transcript, manifest, "n8-parent")
        self.assertTrue(rejected["post_oracle"])
        self.assertFalse(rejected["timing_valid"])
        self.assertEqual(rejected["row_count"], 0)
        selector = "n8-parent"
        text = self.valid_integer_divrem_v2_stdout(manifest, selector)
        bad_counter = text.replace("cycles=100000,200000",
                                   "cycles=100000,100000", 1)
        with self.assertRaisesRegex(ValueError, "status contradicts"):
            adapter.validate_cycle_stdout(bad_counter, manifest, selector)
        bad_mode_oracle = text.replace("MODE_ORACLE|full-width|pass|checksum=",
                                       "MODE_ORACLE|full-width|fail|checksum=", 1)
        with self.assertRaisesRegex(ValueError, "mode input oracle"):
            adapter.validate_cycle_stdout(bad_mode_oracle, manifest, selector)
        runner = adapter._runner({"workload_id": "integer-divrem-cost-sensitivity-v2"})
        self.assertEqual(runner.count("./program"), len(manifest["variants"]))

    def test_integer_divrem_n64_mode_crosswalk_contract_and_qemu_gate(self):
        manifest = adapter.fixed_manifest("integer-divrem-cost-sensitivity-n64-v1")
        self.assertEqual(adapter.validate_manifest(manifest), manifest)
        self.assertEqual(set(manifest["variants"]), {
            "n64-rocket-scalar", "n64-saturn-scalar", "n64-parent",
            "n64-element3", "n64-element4"})
        for sample, first in (
                (1, "n64-rocket-scalar"),
                (2, "n64-element4")):
            identity = {"workload_id": manifest["workload_id"], "sample": sample,
                        "nonce": f"n64-sample-{sample}",
                        "progress_interval_seconds": 0}
            runner = adapter._runner(identity)
            ordered = manifest["measurement"]["role_order_by_sample"][str(sample)]
            self.assertEqual(ordered[0], first)
            self.assertLess(runner.index(f"SATURN_ROLE_BEGIN|{first}|"),
                            runner.index("SATURN_ROLE_BEGIN|" + ordered[1] + "|"))
            self.assertEqual(runner.count("./program"), 5)

        results = {}
        for selector, variant in manifest["variants"].items():
            valid = self.valid_integer_divrem_v2_stdout(manifest, selector)
            parsed = adapter.validate_cycle_stdout(valid, manifest, selector)
            self.assertEqual(parsed["row_count"], 80)
            self.assertTrue(parsed["post_oracle"])
            self.assertTrue(parsed["timing_valid"])
            n = variant["trip_count"]
            failed_scale = (
                "COUNTER_SCALE|iterations=16384,32768|cycles=100000,90000"
                "|checksum=0599ae09c814983f,af4a122d254e2fc6|fail")
            correctness_only = "\n".join([
                manifest["correctness"]["initial_stdout_by_trip_count"][str(n)],
                failed_scale, "MODE_PRECHECK|small|pass",
                "MODE_PRECHECK|full-width|pass", "COUNTER_GATE|fail|timing=not-run",
                "POST_ORACLE|pass",
            ]) + "\n"
            results[selector] = adapter.validate_cycle_stdout(
                correctness_only, manifest, selector)
        group = adapter.validate_integer_divrem_v2_groups(manifest, results)["64"]
        self.assertEqual(group["status"], "counter-gate-failed")
        self.assertFalse(group["comparison_usable"])
        self.assertEqual(group["roles_with_valid_timing"], [])
        self.assertEqual(len(group["roles_without_timing"]), 5)

    def test_integer_divrem_v2_keeps_matched_roles_when_one_gate_fails(self):
        manifest = adapter.fixed_manifest("integer-divrem-cost-sensitivity-v2")
        results = {}
        for selector, variant in manifest["variants"].items():
            n = variant["trip_count"]
            if selector == "n256-saturn-scalar":
                transcript = "\n".join([
                    manifest["correctness"]["initial_stdout_by_trip_count"][str(n)],
                    "COUNTER_SCALE|iterations=16384,32768|cycles=100000,100000"
                    "|checksum=0599ae09c814983f,af4a122d254e2fc6|fail",
                    "MODE_PRECHECK|small|pass",
                    "MODE_PRECHECK|full-width|pass",
                    "COUNTER_GATE|fail|timing=not-run",
                    "POST_ORACLE|pass",
                ]) + "\n"
            else:
                transcript = self.valid_integer_divrem_v2_stdout(manifest, selector)
            results[selector] = adapter.validate_cycle_stdout(
                transcript, manifest, selector)

        groups = adapter.validate_integer_divrem_v2_groups(manifest, results)
        self.assertEqual(groups["8"]["status"], "complete")
        self.assertTrue(groups["8"]["comparison_usable"])
        self.assertEqual(len(groups["8"]["roles_with_valid_timing"]), 5)
        self.assertEqual(groups["256"]["status"], "partial")
        self.assertTrue(groups["256"]["comparison_usable"])
        self.assertEqual(len(groups["256"]["roles_with_valid_timing"]), 4)
        self.assertEqual(groups["256"]["roles_without_timing"],
                         ["n256-saturn-scalar"])
        self.assertEqual(groups["256"]["matched_row_count_per_valid_role"], 80)

    def test_divrem_n12_element3_contract_validates_exact_pair_and_balanced_order(self):
        manifest = adapter.fixed_manifest("integer-divrem-element3-n12-v1")
        self.assertEqual(adapter.validate_manifest(manifest), manifest)
        self.assertEqual(set(manifest["variants"]), {"parent", "element3"})
        for sample, first in ((1, "parent"), (2, "element3")):
            runner = adapter._runner({
                "workload_id": "integer-divrem-element3-n12-v1",
                "sample": sample, "nonce": f"sample-{sample}",
                "progress_interval_seconds": 0,
            })
            self.assertLess(runner.index(f"SATURN_ROLE_BEGIN|{first}|"),
                            runner.index("SATURN_ROLE_BEGIN|" +
                                         ("element3" if first == "parent" else "parent") + "|"))
            self.assertEqual(runner.count("./program"), 2)

        selector = "element3"
        initial = manifest["correctness"]["initial_stdout_by_trip_count"]["12"]
        failed_scale = ("COUNTER_SCALE|iterations=16384,32768|cycles=100000,100000"
                        "|checksum=0599ae09c814983f,af4a122d254e2fc6|fail")
        failed = "\n".join([
            initial, failed_scale, "MODE_PRECHECK|small|pass",
            "MODE_PRECHECK|full-width|pass", "COUNTER_GATE|fail|timing=not-run",
            "POST_ORACLE|pass",
        ]) + "\n"
        parsed = adapter.validate_cycle_stdout(failed, manifest, selector)
        self.assertTrue(parsed["post_oracle"])
        self.assertFalse(parsed["timing_valid"])
        self.assertEqual(parsed["row_count"], 0)

        passing = self.valid_integer_divrem_v2_stdout(manifest, selector)
        passing = passing.replace("integer-divrem-cycle-v2,N=8",
                                  "integer-divrem-cycle-v2,N=12")
        passed = adapter.validate_cycle_stdout(passing, manifest, selector)
        self.assertTrue(passed["timing_valid"])
        self.assertEqual(passed["trip_count"], 12)
        self.assertEqual(passed["row_count"], 80)
        with self.assertRaisesRegex(ValueError, "initial correctness"):
            adapter.validate_cycle_stdout(passing.replace("N=12", "N=8", 1),
                                          manifest, selector)

    def test_divrem_n12_element4_contract_validates_exact_pair_and_balanced_order(self):
        manifest = adapter.fixed_manifest("integer-divrem-element4-n12-v1")
        self.assertEqual(adapter.validate_manifest(manifest), manifest)
        self.assertEqual(set(manifest["variants"]), {"parent", "element4"})
        for sample, first in ((1, "parent"), (2, "element4")):
            runner = adapter._runner({
                "workload_id": "integer-divrem-element4-n12-v1",
                "sample": sample, "nonce": f"element4-sample-{sample}",
                "progress_interval_seconds": 0,
            })
            second = "element4" if first == "parent" else "parent"
            self.assertLess(runner.index(f"SATURN_ROLE_BEGIN|{first}|"),
                            runner.index(f"SATURN_ROLE_BEGIN|{second}|"))
            self.assertEqual(runner.count("./program"), 2)

            ordered = manifest["measurement"]["role_order_by_sample"][str(sample)]
            identity = {"workload_id": manifest["workload_id"], "sample": sample,
                        "nonce": f"element4-sample-{sample}",
                        "progress_interval_seconds": 0}
            markers = [
                f"SATURN_GENERIC_C_BEGIN|workload={identity['workload_id']}"
                f"|sample={sample}|nonce={identity['nonce']}",
                "SATURN_GENERIC_C_PROBE_PASS|sha=" + "a" * 64,
            ]
            for name in ordered:
                markers.extend([
                    f"SATURN_ROLE_BEGIN|{name}|elf={manifest['variants'][name]['elf_sha256']}",
                    f"SATURN_ROLE_END|{name}|status=0",
                ])
            markers.append("SATURN_GENERIC_C_COLLECTION=0")
            progress = adapter.validate_guest_progress_markers(
                "\n".join(markers), identity, manifest)
            self.assertEqual(list(progress["roles"]), ordered)
            wrong_order = markers.copy()
            wrong_order[2:6] = wrong_order[4:6] + wrong_order[2:4]
            with self.assertRaisesRegex(ValueError, "role-entry marker/order"):
                adapter.validate_guest_progress_markers(
                    "\n".join(wrong_order), identity, manifest)

        for selector in manifest["variants"]:
            with self.subTest(selector=selector):
                parsed = adapter.validate_cycle_stdout(
                    self.valid_integer_divrem_v2_stdout(manifest, selector),
                    manifest, selector)
                self.assertTrue(parsed["timing_valid"])
                self.assertEqual(parsed["trip_count"], 12)
                self.assertEqual(parsed["row_count"], 80)

        initial = manifest["correctness"]["initial_stdout_by_trip_count"]["12"]
        failed = "\n".join([
            initial,
            "COUNTER_SCALE|iterations=16384,32768|cycles=100000,100000"
            "|checksum=0599ae09c814983f,af4a122d254e2fc6|fail",
            "MODE_PRECHECK|small|pass", "MODE_PRECHECK|full-width|pass",
            "COUNTER_GATE|fail|timing=not-run", "POST_ORACLE|pass",
        ]) + "\n"
        parsed = adapter.validate_cycle_stdout(failed, manifest, "element4")
        self.assertTrue(parsed["post_oracle"])
        self.assertFalse(parsed["timing_valid"])
        self.assertEqual(parsed["row_count"], 0)

    def test_integrated_v1_n12_stock_contract_is_exact_and_fails_closed_on_timing_gate(self):
        manifest = adapter.fixed_manifest("integer-divrem-stock-integrated-n12-v1")
        self.assertEqual(adapter.validate_manifest(manifest), manifest)
        self.assertEqual(set(manifest["variants"]), {"stock", "parent", "integrated_v1"})
        all_timed = {
            role: {"timing_valid": True, "row_count": 80}
            for role in manifest["variants"]
        }
        summary = adapter._n12_comparison_summary(all_timed)
        self.assertEqual(summary["status"], "complete")
        self.assertTrue(summary["comparison_usable"])
        self.assertEqual(summary["expected_role_count"], 3)
        partial = dict(all_timed)
        partial["integrated_v1"] = {"timing_valid": False, "row_count": 0}
        summary = adapter._n12_comparison_summary(partial)
        self.assertEqual(summary["status"], "partial")
        self.assertTrue(summary["comparison_usable"])
        self.assertEqual(summary["roles_without_valid_timing"], ["integrated_v1"])
        self.assertIn(manifest["workload_id"], adapter.LOCKED_ROOTFS_OVERLAY_WORKLOADS)
        for sample in (1, 2):
            order = manifest["measurement"]["role_order_by_sample"][str(sample)]
            runner = adapter._runner({
                "workload_id": manifest["workload_id"], "sample": sample,
                "nonce": f"stock-integrated-{sample}", "progress_interval_seconds": 0,
            })
            positions = [runner.index(f"SATURN_ROLE_BEGIN|{role}|") for role in order]
            self.assertEqual(positions, sorted(positions))
            self.assertEqual(runner.count("./program"), 3)

        selector = "integrated_v1"
        initial = manifest["correctness"]["initial_stdout_by_trip_count"]["12"]
        failed_scale = (
            "COUNTER_SCALE|iterations=16384,32768|cycles=300000,100000"
            "|checksum=0599ae09c814983f,af4a122d254e2fc6|fail")
        output = "\n".join([
            initial, failed_scale, "MODE_PRECHECK|small|pass",
            "MODE_PRECHECK|full-width|pass", "COUNTER_GATE|fail|timing=not-run",
            "POST_ORACLE|pass",
        ]) + "\n"
        parsed = adapter.validate_cycle_stdout(output, manifest, selector)
        self.assertTrue(parsed["post_oracle"])
        self.assertFalse(parsed["timing_valid"])
        self.assertEqual(parsed["row_count"], 0)

    def test_tsvc_fixed_contract_and_runner_are_narrow(self):
        manifest = adapter.fixed_manifest("tsvc-s116-cycle-v1")
        self.assertEqual(adapter.validate_manifest(manifest), manifest)
        runner = adapter._runner({"workload_id": "tsvc-s116-cycle-v1"})
        self.assertIn("./program s116 --init_mode=custom_seed=17", runner)
        self.assertIn("./program s116_ref --init_mode=custom_seed=17", runner)
        self.assertEqual(runner.count("./program s116 --init_mode=custom_seed=17"), 4)
        self.assertEqual(runner.count("./program s116_ref --init_mode=custom_seed=17"), 1)
        altered = dict(manifest)
        altered["runner_contract"] = dict(manifest["runner_contract"])
        altered["runner_contract"]["commands"] = dict(manifest["runner_contract"]["commands"])
        altered["runner_contract"]["commands"]["scalar"] = ["s000"]
        with self.assertRaisesRegex(ValueError, "fixed"):
            adapter.validate_manifest(altered)

    def test_guest_runner_emits_role_boundaries_and_optional_cpu_progress(self):
        identity = {"workload_id": "tsvc-s2102-cycle-v1", "sample": 2,
                    "nonce": "diagnostic-test", "progress_interval_seconds": 60}
        script = adapter._runner(identity)
        subprocess_result = adapter.subprocess.run(
            ["sh", "-n"], input=script, text=True, capture_output=True, check=False)
        self.assertEqual(subprocess_result.returncode, 0, subprocess_result.stderr)
        self.assertIn("SATURN_GENERIC_C_BEGIN|workload=%s|sample=%s|nonce=%s", script)
        self.assertLess(script.index("SATURN_GENERIC_C_BEGIN|"),
                        script.index('test ! -e "$RESULT"'))
        self.assertLess(script.index("SATURN_GENERIC_C_BEGIN|"),
                        script.index('mkdir -p "$RESULT/variants" "$ROOT/work"'))
        self.assertIn("SATURN_GENERIC_C_PROBE_PASS|sha=%s", script)
        self.assertEqual(script.count("SATURN_ROLE_BEGIN|"), 2)
        self.assertEqual(script.count("SATURN_ROLE_END|"), 2)
        self.assertEqual(script.count("SATURN_ROLE_EXEC_OK|"), 2)
        self.assertIn('readlink "/proc/$pid/exe"', script)
        self.assertIn("SATURN_ROLE_PROGRESS|scalar-control|pid=%s", script)
        self.assertIn('cat "/proc/$pid/stat"', script)
        self.assertIn('[ "$#" -lt 15 ] || [ "$3" = "Z" ]; then break', script)
        default_script = adapter._runner({"workload_id": "tsvc-s2102-cycle-v1"})
        self.assertNotIn("SATURN_ROLE_PROGRESS|", default_script)
        one_second_script = adapter._runner(
            dict(identity, progress_interval_seconds=1))
        self.assertIn("sleep 1", one_second_script)
        with self.assertRaisesRegex(ValueError, "progress interval"):
            adapter._runner(dict(identity, progress_interval_seconds=601))

    def test_guest_progress_parser_binds_entry_probe_and_role_order(self):
        manifest = adapter.fixed_manifest("integer-divrem-cost-sensitivity-v2")
        identity = {"workload_id": manifest["workload_id"], "sample": 1,
                    "nonce": "parser-test", "progress_interval_seconds": 30}
        lines = ["SATURN_GENERIC_C_BEGIN|workload=integer-divrem-cost-sensitivity-v2|sample=1|nonce=parser-test",
                 "SATURN_GENERIC_C_PROBE_PASS|sha=" + "a" * 64]
        for name, variant in manifest["variants"].items():
            lines.append(f"SATURN_ROLE_BEGIN|{name}|elf={variant['elf_sha256']}")
            lines.append(
                f"SATURN_ROLE_EXEC_OK|{name}|pid=17|elf={variant['elf_sha256']}")
            lines.extend([f"SATURN_ROLE_PROGRESS|{name}|pid=17|utime_ticks=10|stime_ticks=2",
                          f"SATURN_ROLE_PROGRESS|{name}|pid=17|utime_ticks=15|stime_ticks=3"])
            lines.append(f"SATURN_ROLE_END|{name}|status=0")
        lines.append("SATURN_GENERIC_C_COLLECTION=0")
        parsed = adapter.validate_guest_progress_markers("\n".join(lines), identity, manifest)
        self.assertTrue(parsed["runner_entered"])
        self.assertEqual(parsed["roles"]["n8-parent"]["cpu_progress_samples"], 2)
        self.assertTrue(parsed["roles"]["n8-parent"]["cpu_ticks_increased_between_samples"])
        self.assertTrue(parsed["roles"]["n8-parent"]["cpu_ticks_observed"])
        self.assertTrue(parsed["roles"]["n8-parent"]["exec_confirmed"])
        malformed = lines.copy()
        malformed[3] = malformed[3].replace("pid=17", "pid=0")
        with self.assertRaisesRegex(ValueError, "malformed or misattributed guest exec"):
            adapter.validate_guest_progress_markers("\n".join(malformed), identity, manifest)
        malformed = lines.copy()
        malformed[4] = malformed[4].replace("pid=17", "pid=0")
        with self.assertRaisesRegex(ValueError, "malformed or misattributed"):
            adapter.validate_guest_progress_markers("\n".join(malformed), identity, manifest)
        missing_role = lines.copy()
        del missing_role[2]
        with self.assertRaisesRegex(ValueError, "role-entry marker/order"):
            adapter.validate_guest_progress_markers("\n".join(missing_role), identity, manifest)
        with self.assertRaisesRegex(ValueError, "performance-candidate UART"):
            adapter.validate_guest_progress_markers(
                "\n".join(lines), dict(identity, progress_interval_seconds=0), manifest)

    def test_diagnostic_runner_observes_guest_process_cpu_and_reaps_completion(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "guest-root"
            (root / "bundle/programs").mkdir(parents=True)
            (root / "rvv-probe").write_text("#!/bin/sh\nexit 0\n")
            (root / "rvv-probe").chmod(0o500)
            program = (root / "bundle/programs/cpu-job")
            source = (
                "#include <time.h>\n"
                "int main(void) { struct timespec t, end; volatile unsigned long n=0; "
                "clock_gettime(CLOCK_MONOTONIC, &end); t=end; end.tv_sec += 2; "
                "do { ++n; if ((n & 1048575UL) == 0) clock_gettime(CLOCK_MONOTONIC, &t); } "
                "while (t.tv_sec < end.tv_sec || "
                "(t.tv_sec == end.tv_sec && t.tv_nsec < end.tv_nsec)); return n == 0; }\n")
            compiled = adapter.subprocess.run(
                ["cc", "-O0", "-x", "c", "-o", str(program), "-"],
                input=source, text=True, capture_output=True, check=False)
            self.assertEqual(compiled.returncode, 0, compiled.stderr)
            program_sha = hashlib.sha256(program.read_bytes()).hexdigest()
            manifest = {"workload_id": "synthetic-progress-test",
                        "runner_contract": {"commands": {"cpu-job": []}},
                        "variants": {"cpu-job": {"path": "programs/cpu-job",
                                                   "elf_sha256": program_sha}}}
            identity = {"workload_id": manifest["workload_id"], "sample": 3,
                        "nonce": "cpu-progress-test", "progress_interval_seconds": 1}
            with mock.patch.object(adapter, "WORKLOAD_ROOT", str(root)), \
                 mock.patch.object(adapter, "fixed_manifest", return_value=manifest):
                # Host `sync` can wait on unrelated shared filesystems; the
                # test exercises guest marker logic, not durable guest writes.
                script = adapter._runner(identity).rsplit("\nsync", 1)[0] + "\n"
            run = adapter.subprocess.run(["sh"], input=script, text=True,
                                         capture_output=True, timeout=10, check=False)
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertIn("SATURN_ROLE_BEGIN|cpu-job|elf=" + program_sha, run.stdout)
            self.assertIn("SATURN_ROLE_EXEC_OK|cpu-job|pid=", run.stdout)
            self.assertIn("SATURN_ROLE_END|cpu-job|status=0", run.stdout)
            marker_result = adapter.validate_guest_progress_markers(
                run.stdout, identity, manifest)
            self.assertTrue(marker_result["roles"]["cpu-job"]["exec_confirmed"])
            self.assertGreaterEqual(marker_result["roles"]["cpu-job"]["cpu_progress_samples"], 1)
            self.assertTrue((root / "result/job.status").read_text().strip() == "0")

    def test_tsvc_stdout_requires_one_timing_row_and_exact_hash_record(self):
        manifest = adapter.fixed_manifest("tsvc-s116-cycle-v1")
        manifest = dict(manifest)
        manifest["correctness"] = dict(manifest["correctness"], selector="s116")
        stdout = "s116 | 123456 | 1.25 | 0x1.4p+0\nOUTPUT_HASH|s116|0123456789abcdef\n"
        parsed = adapter.validate_cycle_stdout(stdout, manifest)
        self.assertEqual(parsed["raw_cycles"], 123456)
        self.assertEqual(parsed["output_hash"], "0123456789abcdef")
        intrinsic = "s116_ref | 234567 | 1.25 | 0x1.4p+0\nOUTPUT_HASH|s116_ref|0123456789abcdef\n"
        self.assertEqual(adapter.validate_cycle_stdout(intrinsic, manifest,
                                                       selector="s116_ref")["selector"],
                         "s116_ref")
        invalid = (
            "s116 | 0 | 1.25 | 0x1.4p+0\nOUTPUT_HASH|s116|0123456789abcdef\n",
            "s116 | 123456 | nan | 0x1.4p+0\nOUTPUT_HASH|s116|0123456789abcdef\n",
            stdout + "s116 | 123456 | 1.25 | 0x1.4p+0\n",
            "s000 | 123456 | 1.25 | 0x1.4p+0\nOUTPUT_HASH|s000|0123456789abcdef\n",
            "s116 | 123456 | 1.25 | 0x1.4p+0\n",
        )
        for text in invalid:
            with self.subTest(text=text), self.assertRaises(ValueError):
                adapter.validate_cycle_stdout(text, manifest)

    def test_s2102_contract_is_exact_two_role_rdcycle_sum_oracle(self):
        manifest = adapter.fixed_manifest("tsvc-s2102-cycle-v1")
        self.assertEqual(set(manifest["variants"]), {"scalar-control", "request0"})
        self.assertEqual(manifest["correctness"]["selector"], "s2102")
        self.assertEqual(manifest["correctness"]["seed"], 17)
        self.assertEqual(manifest["measurement"]["counter"], "rdcycle")
        self.assertEqual(manifest["measurement"]["result_field"], "cycle_delta")
        self.assertEqual(manifest["runner_contract"]["order"],
                         ["scalar-control", "request0"])
        self.assertEqual(manifest["runner_contract"]["commands"], {
            "scalar-control": ["s2102", "--init_mode=custom_seed=17"],
            "request0": ["s2102", "--init_mode=custom_seed=17"]})
        runner = adapter._runner({"workload_id": "tsvc-s2102-cycle-v1"})
        self.assertEqual(runner.count("./program s2102 --init_mode=custom_seed=17"), 2)
        self.assertNotEqual(manifest["variants"]["scalar-control"]["elf_sha256"],
                            manifest["variants"]["request0"]["elf_sha256"])
        parsed = adapter.validate_cycle_stdout(
            "s2102 | 123456 | 256 | 0x1p+8\nOUTPUT_HASH|s2102|acd96c78c2c8fb25\n",
                                               manifest)
        self.assertEqual(parsed["cycle_delta"], 123456)
        self.assertEqual(parsed["counter"], "rdcycle")
        self.assertEqual(parsed["checksum_value"], 256)
        self.assertEqual(parsed["output_hash"], "acd96c78c2c8fb25")
        for invalid in (
                "s000 | 123456 | 256 | 0x1p+8\nOUTPUT_HASH|s000|acd96c78c2c8fb25\n",
                "s2102 | 123456 | 255 | 0x1.fcp+7\nOUTPUT_HASH|s2102|acd96c78c2c8fb25\n",
                "s2102 | 123456 | 256 | 0x1.fcp+7\nOUTPUT_HASH|s2102|acd96c78c2c8fb25\n",
                "s2102 | 0 | 256 | 0x1p+8\nOUTPUT_HASH|s2102|acd96c78c2c8fb25\n",
                "s2102 | 123456 | 256 | 0x1p+8\n",
                "s2102 | 123456 | 256 | 0x1p+8\nOUTPUT_HASH|s2102|0000000000000000\n",
                "s2102 | 123456 | 256 | 0x1p+8\nOUTPUT_HASH|s2102|acd96c78c2c8fb25\nOUTPUT_HASH|s2102|acd96c78c2c8fb25\n",
                "s2102 | 123456 | 256 | 0x1p+8\nOUTPUT_HASH|s2102|acd96c78c2c8fb25\ns2102 | 2 | 256 | 0x1p+8\nOUTPUT_HASH|s2102|acd96c78c2c8fb25\n"):
            with self.subTest(stdout=invalid), self.assertRaises(ValueError):
                adapter.validate_cycle_stdout(invalid, manifest)
        for alter in ("remove-role", "wrong-hash"):
            changed = json.loads(json.dumps(manifest))
            if alter == "remove-role":
                del changed["variants"]["request0"]
            else:
                changed["variants"]["request0"]["elf_sha256"] = "0" * 64
            with self.subTest(alter=alter), self.assertRaisesRegex(ValueError, "fixed"):
                adapter.validate_manifest(changed)

    def test_tsvc_validation_batch_is_fixed_and_pairs_original_references(self):
        manifest = adapter.fixed_manifest("tsvc-validation-batch-v1")
        self.assertEqual(adapter.validate_manifest(manifest), manifest)
        self.assertEqual(manifest["correctness"]["kernels"], ["s000", "s112", "s122"])
        self.assertEqual(len(manifest["variants"]), 12)
        self.assertFalse(manifest["measurement"]["measurement_valid_for_final_claim"])
        parsed_results = {}
        for name, item in manifest["variants"].items():
            kernel = item["kernel"]
            expected = manifest["correctness"]["expected_checksums_by_role"][item["role"]][kernel]
            decimal = format(float.fromhex(expected), ".9g")
            stdout = (
                "Custom seed initialization with seed: 17\n"
                "Loop | InstCount | Checksum | Checksum(Hex)\n"
                f"{kernel} | 1000 | {decimal} | {expected}\n"
                f"{kernel}_ref | 2000 | {decimal} | {expected}\n")
            parsed = adapter.validate_cycle_stdout(stdout, manifest, name)
            parsed_results[name] = parsed
            self.assertEqual(parsed["kernel"], kernel)
            self.assertEqual(parsed["row_count"], 2)
            self.assertFalse(parsed["timing_valid"])
            for invalid in (
                    stdout.replace(f"{kernel}_ref |", "s999_ref |"),
                    stdout.replace(f"{kernel}_ref | 2000", f"{kernel}_ref | 0"),
                    stdout.replace(expected, "0x1p+1", 1),
                    stdout.rsplit("\n", 2)[0] + "\n"):
                with self.subTest(variant=name, invalid=invalid), self.assertRaises(ValueError):
                    adapter.validate_cycle_stdout(invalid, manifest, name)
        runner = adapter._runner({"workload_id": manifest["workload_id"]})
        self.assertIn("SATURN_TSVC_PROCESS|phase=start|role=scalar|kernel=s000|elf=", runner)
        self.assertIn("SATURN_TSVC_PROCESS|phase=complete|role=scalar|kernel=s000|status=%s", runner)
        self.assertIn("SATURN_PROGRESS_DEVICE=/dev/console", runner)
        self.assertNotIn("SATURN_ROLE_PROGRESS|", runner)
        groups = adapter._validate_tsvc_validation_batch_groups(manifest, parsed_results)
        self.assertEqual(groups["s112"]["cross_role_checksum_within_tolerance"], 1e-5)
        drifted = dict(parsed_results)
        changed = dict(parsed_results["bypass_s000"])
        changed["checksums"] = dict(changed["checksums"],
                                     s000="0x1.7p+15", s000_ref="0x1.7p+15")
        drifted["bypass_s000"] = changed
        with self.assertRaisesRegex(ValueError, "frozen oracle"):
            adapter._validate_tsvc_validation_batch_groups(manifest, drifted)

    def test_tsvc_validation_batch_guest_progress_is_exact_and_fail_closed(self):
        manifest = adapter.fixed_manifest("tsvc-validation-batch-v1")
        identity = {"workload_id": manifest["workload_id"], "sample": 2,
                    "nonce": "tsvc-marker-test", "progress_interval_seconds": 0}
        lines = [
            "SATURN_GENERIC_C_BEGIN|workload=tsvc-validation-batch-v1|sample=2|nonce=tsvc-marker-test",
            "SATURN_GENERIC_C_PROBE_PASS|sha=" + "a" * 64,
        ]
        for name, variant in manifest["variants"].items():
            role, kernel, elf = variant["role"], variant["kernel"], variant["elf_sha256"]
            lines.extend([
                f"SATURN_ROLE_BEGIN|{name}|elf={elf}",
                f"SATURN_TSVC_PROCESS|phase=start|role={role}|kernel={kernel}|elf={elf}",
                f"SATURN_TSVC_PROGRESS|role={role}|phase=main-entry",
                f"SATURN_TSVC_PROGRESS|role={role}|phase=init-complete",
                f"SATURN_TSVC_PROGRESS|role={role}|phase=kernel-start|kernel={kernel}",
                f"SATURN_TSVC_PROGRESS|role={role}|phase=kernel-complete|kernel={kernel}",
                f"SATURN_TSVC_PROGRESS|role={role}|phase=kernel-start|kernel={kernel}_ref",
                f"SATURN_TSVC_PROGRESS|role={role}|phase=kernel-complete|kernel={kernel}_ref",
                f"SATURN_TSVC_PROGRESS|role={role}|phase=main-complete",
                f"SATURN_TSVC_PROCESS|phase=complete|role={role}|kernel={kernel}|status=0",
                f"SATURN_ROLE_END|{name}|status=0",
            ])
        lines.append("SATURN_GENERIC_C_COLLECTION=0")
        parsed = adapter.validate_guest_progress_markers("\n".join(lines), identity, manifest)
        self.assertTrue(parsed["runner_entered"])
        self.assertEqual(len(parsed["roles"]), 12)
        self.assertEqual(parsed["roles"]["saturn_s112"]["benchmark_progress"][-1],
                         {"phase": "main-complete", "status": "complete"})
        for alteration in (
                lambda data: data[:8] + data[9:],
                lambda data: data[:5] + [data[6], data[5]] + data[7:],
                lambda data: data[:-1],
                lambda data: data[:3] + [data[3].replace("role=scalar", "role=saturn")] + data[4:]):
            with self.subTest(alteration=alteration), self.assertRaises(ValueError):
                adapter.validate_guest_progress_markers("\n".join(alteration(lines)), identity, manifest)

    def test_s31111_fixed_contract_keeps_intrinsic_as_unique_elf_alias(self):
        manifest = adapter.fixed_manifest("tsvc-s31111-cycle-v1")
        self.assertEqual(adapter.validate_manifest(manifest), manifest)
        self.assertEqual(set(manifest["variants"]), {
            "scalar", "stock_gcc", "saturn_gcc", "profitability_bypass",
            "intrinsic_reference"})
        self.assertEqual(len({v["path"] for v in manifest["variants"].values()}), 4)
        intrinsic = manifest["variants"]["intrinsic_reference"]
        saturn = manifest["variants"]["saturn_gcc"]
        self.assertEqual(intrinsic["path"], saturn["path"])
        self.assertEqual(intrinsic["elf_sha256"], saturn["elf_sha256"])
        self.assertEqual(intrinsic["alias_of"], "saturn_gcc")
        runner = adapter._runner({"workload_id": manifest["workload_id"]})
        self.assertEqual(runner.count("./program s31111 --init_mode=custom_seed=17"), 4)
        self.assertEqual(runner.count("./program s31111_ref --init_mode=custom_seed=17"), 1)

    def test_s31111_stdout_requires_two_exact_oracles_and_one_timing_row(self):
        manifest = adapter.fixed_manifest("tsvc-s31111-cycle-v1")
        expected = "S31111_ORACLE result_bits=4205e000 expected_bits=4205e000 input_fnv64=a7e1574711afa3a1"

        def stdout(selector="s31111", cycles="123456", checksum="16063.9346",
                   hex_checksum="0x1.f5ff7ap+13", first=None, second=None, extra=""):
            if first is None:
                first = selector + " | " + expected
            if second is None:
                second = expected
            return (first + "\n" + second + "\n" + cycles + " | " + checksum
                    + " | " + hex_checksum + "\n" + extra)

        parsed = adapter.validate_cycle_stdout(stdout(), manifest)
        self.assertEqual(parsed["raw_cycles"], 123456)
        self.assertEqual(parsed["oracle_record_count"], 2)
        self.assertEqual(parsed["oracle_result_bits"], "4205e000")
        intrinsic = adapter.validate_cycle_stdout(stdout(selector="s31111_ref"), manifest,
                                                  selector="s31111_ref")
        self.assertEqual(intrinsic["selector"], "s31111_ref")

        invalid = (
            stdout(second=""),
            stdout(extra=expected + "\n"),
            stdout(first="s31111 | S31111_ORACLE result_bits=4205e001 expected_bits=4205e000 input_fnv64=a7e1574711afa3a1"),
            stdout(second="S31111_ORACLE result_bits=4205e000 expected_bits=4205e000 input_fnv64=0000000000000000"),
            stdout(selector="s000"),
            stdout(cycles="0"),
            stdout(cycles="nan"),
            stdout(checksum="nan"),
            stdout(hex_checksum="0x1.0p+0"),
            stdout(extra="123457 | 16063.9346 | 0x1.f5ff7ap+13\n"),
        )
        for text in invalid:
            with self.subTest(stdout=text), self.assertRaises(ValueError):
                adapter.validate_cycle_stdout(text, manifest)

        changed = json.loads(json.dumps(manifest))
        changed["correctness"]["expected_result_bits"] = "00000000"
        with self.assertRaisesRegex(ValueError, "fixed"):
            adapter.validate_manifest(changed)

    def test_s31111_guest_result_validates_five_roles_and_oracles(self):
        manifest = adapter.fixed_manifest("tsvc-s31111-cycle-v1")
        oracle = "S31111_ORACLE result_bits=4205e000 expected_bits=4205e000 input_fnv64=a7e1574711afa3a1"
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            identity = {"workload_id": manifest["workload_id"], "sample": 0}
            (root / "identity.json").write_text(json.dumps(identity))
            (root / "job.status").write_text("0\n")
            (root / "collection.status").write_text("0\n")
            (root / "cpuinfo.txt").write_text("processor : 0\n")
            (root / "uname.txt").write_text("Linux test\n")
            (root / "variants").mkdir()
            for index, (role, variant) in enumerate(manifest["variants"].items()):
                result = root / "variants"
                (result / (role + ".status")).write_text("0\n")
                (result / (role + ".elf.sha256")).write_text(variant["elf_sha256"] + "  program\n")
                selector = variant["selector"]
                stdout = (selector + " | " + oracle + "\n" + oracle + "\n"
                          + str(1000 + index) + " | 16063.9346 | 0x1.f5ff7ap+13\n")
                (result / (role + ".stdout")).write_text(stdout)
            (root / "probe.txt").write_text("RVV probe passed\n")
            (root / "probe.sha256").write_text("a" * 64 + "  rvv-probe\n")
            parsed = adapter.validate_guest_result(root, identity)
            self.assertEqual(set(parsed["guest_results"]), set(manifest["variants"]))
            self.assertEqual(len(parsed["guest_results"]), 5)

            wrong = root / "variants" / "intrinsic_reference.stdout"
            valid_intrinsic = wrong.read_text()
            wrong.write_text(valid_intrinsic.replace(
                "16063.9346 | 0x1.f5ff7ap+13",
                "16064.0 | 0x1.f600000000000p+13", 1))
            with self.assertRaisesRegex(ValueError, "checksums differ"):
                adapter.validate_guest_result(root, identity)

            wrong.write_text(valid_intrinsic)
            wrong.write_text(wrong.read_text().replace("result_bits=4205e000",
                                                       "result_bits=4205e001", 1))
            with self.assertRaisesRegex(ValueError, "oracle"):
                adapter.validate_guest_result(root, identity)

    def test_tsvc_stage_copies_unique_elfs_and_keeps_five_selector_runs(self):
        import yaml
        manifest = adapter.fixed_manifest("tsvc-s116-cycle-v1")
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            bundle = root / "bundle"
            (bundle / "programs").mkdir(parents=True)
            manifest_path = bundle / "manifest.json"
            manifest_path.write_text(json.dumps(manifest))
            for name in {item["path"] for item in manifest["variants"].values()}:
                (bundle / name).write_bytes(name.encode())
            platform = root / "platform.json"
            platform.write_text("{}\n")
            runtime = root / "runtime.yaml"
            runtime.write_text(yaml.safe_dump({"run_farm": {}, "metasimulation": {},
                                               "target_config": {}, "workload": {}}))
            boot, probe, driver_tar = root / "boot.bin", root / "probe", root / "driver.tar"
            boot.write_bytes(b"accepted boot")
            probe.write_bytes(b"RVV probe")
            driver_tar.write_bytes(b"driver bundle")
            chipyard = root / "chipyard"
            chia = root / "chia_262"
            runtime_policy = chia / "chia/firesim/runtime_policy.py"
            runtime_policy.parent.mkdir(parents=True)
            runtime_policy.write_text("# reviewed policy\n")
            native = root / "native-adapter.py"
            native.write_text("'config_runtime_saturn_gate.yaml'\n'config_hwdb.yaml'\n"
                              'FIRESIM_DIR = "/home/ray/firesim"\n'
                              'DEPLOY_DIR = f"{FIRESIM_DIR}/deploy"\n'
                              "system_known_hosts='/home/ubuntu/.ssh/known_hosts'\n")
            site = {"worker_id": "i-06397d31ea48ce801", "chipyard_root": str(chipyard),
                    "worker_ip": "192.0.2.10", "known_hosts": str(root / "known_hosts"),
                    "artifacts": {"driver": {"sha256": adapter.DRIVER_SHA},
                                  "base_bootbinary": {"path": str(boot),
                                                      "sha256": adapter.sha256(boot)},
                                  "runtime_template": {"path": str(runtime)},
                                  "rvv_probe": {"path": str(probe)},
                                  "driver_bundle": {"path": str(driver_tar)},
                                  "native_manager_adapter": {"path": str(native)}}}
            receipt = {"schema": "saturn-generic-c-intake-v1",
                       "workload_id": manifest["workload_id"],
                       "manifest_sha256": adapter.sha256(manifest_path),
                       "elf_sha256": {k: v["elf_sha256"] for k, v in manifest["variants"].items()}}
            with mock.patch.object(adapter, "verify_bundle", return_value=receipt), \
                 mock.patch.object(adapter, "verify_platform", return_value=site) as platform_mock:
                plan = adapter.stage(bundle, platform, root / "stage")
            stage_ids = adapter.stage_workload_allowlist(manifest["workload_id"])
            calls = platform_mock.call_args_list
            self.assertEqual(calls[0].kwargs["allowed_workload"], stage_ids)
            self.assertEqual(calls[1].kwargs["allowed_workload"], stage_ids + [plan["name"]])
            self.assertEqual(len(calls), 2)
            staged_bundle = root / "stage/overlay/root/saturn-generic-c/bundle"
            self.assertEqual({p.relative_to(staged_bundle).as_posix()
                              for p in (staged_bundle / "programs").iterdir()},
                             {"programs/scalar", "programs/stock", "programs/saturn",
                              "programs/bypass"})
            runner = (root / "stage/overlay/root/saturn-generic-c/run.sh").read_text()
            self.assertEqual(runner.count("./program s116 --init_mode=custom_seed=17"), 4)
            self.assertEqual(runner.count("./program s116_ref --init_mode=custom_seed=17"), 1)
            self.assertEqual(plan["bundle"]["workload_id"], "tsvc-s116-cycle-v1")

    def test_stdout_accepts_exact_protocol_and_all_rows(self):
        result = adapter.validate_cycle_stdout(self.valid_stdout())
        self.assertEqual(result["row_count"], 14)
        self.assertTrue(result["raw_cycles_primary"])

    def test_stdout_rejects_missing_or_altered_rows(self):
        value = self.valid_stdout().replace("reduce_sum,0,2048", "reduce_sum,8,2048", 1)
        with self.assertRaises(ValueError):
            adapter.validate_cycle_stdout(value)
        with self.assertRaises(ValueError):
            adapter.validate_cycle_stdout("\n".join(self.valid_stdout().splitlines()[:-1]))

    @staticmethod
    def valid_reduction_v2_stdout():
        manifest = adapter.fixed_manifest("reduction-cycle-v2")
        out = io.StringIO()
        correctness = manifest["correctness"]
        measurement = manifest["measurement"]
        out.write(correctness["stdout_line"] + "\n")
        out.write(f"# {measurement['protocol']},N={correctness['n']},"
                  f"repetitions={measurement['calls_per_sample']},"
                  f"trials={measurement['trials_per_kernel']},"
                  f"expected={correctness['expected_repeated_sum']}\n")
        out.write(",".join(measurement["csv_columns"]) + "\n")
        writer = csv.writer(out, lineterminator="\n")
        for trial in range(measurement["trials_per_kernel"]):
            for kernel in measurement["kernels"]:
                raw, control = 12000 + trial, 2000
                writer.writerow([kernel, trial, measurement["calls_per_sample"], raw,
                                 control, raw - control,
                                 f"{raw / measurement['calls_per_sample']:.3f}",
                                 f"{(raw - control) / measurement['calls_per_sample']:.3f}"])
        return out.getvalue()

    def test_reduction_v2_fixed_manifest_and_all_rows(self):
        manifest = adapter.fixed_manifest("reduction-cycle-v2")
        self.assertEqual(adapter.validate_manifest(manifest), manifest)
        self.assertEqual(manifest["measurement"]["calls_per_sample"], 512)
        self.assertEqual(manifest["compiler"]["rocket_duplicate_screen"]["elf_sha256"],
                         manifest["variants"]["saturn"]["elf_sha256"])
        parsed = adapter.validate_cycle_stdout(self.valid_reduction_v2_stdout(), manifest)
        self.assertEqual(parsed["row_count"], 10)
        self.assertTrue(parsed["raw_cycles_primary"])
        self.assertTrue(parsed["adjusted_cycles_diagnostic_only"])

    def test_reduction_v2_rejects_missing_rows_and_changed_contract(self):
        manifest = adapter.fixed_manifest("reduction-cycle-v2")
        lines = self.valid_reduction_v2_stdout().splitlines()
        with self.assertRaisesRegex(ValueError, "row count"):
            adapter.validate_cycle_stdout("\n".join(lines[:-1]), manifest)
        changed = dict(manifest)
        changed["measurement"] = dict(manifest["measurement"])
        changed["measurement"]["trials_per_kernel"] += 1
        with self.assertRaisesRegex(ValueError, "fixed generic C contract"):
            adapter.validate_manifest(changed)

    @staticmethod
    def s114_stdout(*, gate_pass=True):
        status = "pass" if gate_pass else "fail"
        gate = "pass|timing=enabled" if gate_pass else "fail|timing=not-run"
        cycles = "1000,2000" if gate_pass else "1000,1000"
        row_a = "s114           |       1000 |             12.5 | 0x1.9p+3"
        row_b = "s114_ref       |       1000 |             12.5 | 0x1.9p+3"
        timing = (row_a + "\n" + row_b if gate_pass else
                  "s114           | NOT_TIMED|s114\n"
                  "s114_ref       | NOT_TIMED|s114_ref")
        return ("COUNTER_SCALE|iterations=16384,32768|cycles=" + cycles + "|"
                "checksum=0599ae09c814983f,af4a122d254e2fc6|" + status + "\n"
                "COUNTER_GATE|" + gate + "\n"
                "num_loops = 302 (151/151 ref)\n" + timing + "\n"
                "FULL_ARRAY_FNV1A|s114|d749dbf1df3a9309\n"
                "FULL_ARRAY_FNV1A|s114_ref|d749dbf1df3a9309\n")

    def test_s114_gate_pass_accepts_complete_target_rows(self):
        manifest = adapter.fixed_manifest("tsvc-s114-direct-strided-cycle-v1")
        self.assertEqual(adapter.validate_manifest(manifest), manifest)
        result = adapter.validate_cycle_stdout(self.s114_stdout(), manifest)
        self.assertTrue(result["timing_valid"])
        self.assertEqual(result["row_count"], 2)
        self.assertEqual(result["raw_cycles"], 1000)

    def test_s114_gate_fail_accepts_selector_prefixed_not_timed_rows(self):
        manifest = adapter.fixed_manifest("tsvc-s114-direct-strided-cycle-v1")
        result = adapter.validate_cycle_stdout(
            self.s114_stdout(gate_pass=False), manifest)
        self.assertFalse(result["timing_valid"])
        self.assertEqual(result["row_count"], 0)
        self.assertIsNone(result["raw_cycles"])

    def test_s114_gate_and_correctness_records_fail_closed(self):
        manifest = adapter.fixed_manifest("tsvc-s114-direct-strided-cycle-v1")
        valid_fail = self.s114_stdout(gate_pass=False)
        malformed = [
            valid_fail + "COUNTER_SCALE|bad\n",
            valid_fail.replace("num_loops = 302 (151/151 ref)", "num_loops = 300 (150/150 ref)"),
            valid_fail.replace("s114           | NOT_TIMED|s114",
                               "s114           | NOT_TIMED|s114_ref"),
            valid_fail.replace("FULL_ARRAY_FNV1A|s114_ref|d749dbf1df3a9309",
                               "FULL_ARRAY_FNV1A|s114_ref|0000000000000000"),
            valid_fail + "s114           | 10 | 1.0 | 0x1.0p+0\n",
        ]
        for text in malformed:
            with self.subTest(text=text[-80:]), self.assertRaises(ValueError):
                adapter.validate_cycle_stdout(text, manifest)

    def test_s114_guest_result_reports_only_counter_valid_roles(self):
        manifest = adapter.fixed_manifest("tsvc-s114-direct-strided-cycle-v1")
        identity = {"workload_id": manifest["workload_id"]}
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "identity.json").write_text(json.dumps(identity))
            (root / "job.status").write_text("0\n")
            (root / "collection.status").write_text("0\n")
            variants = root / "variants"
            variants.mkdir()
            for name, variant in manifest["variants"].items():
                (variants / (name + ".status")).write_text("0\n")
                (variants / (name + ".elf.sha256")).write_text(
                    variant["elf_sha256"] + " program\n")
                (variants / (name + ".stdout")).write_text(self.s114_stdout())
            (root / "probe.txt").write_text("RVV probe passed\n")
            (root / "probe.sha256").write_text("a" * 64 + " probe.txt\n")
            (root / "cpuinfo.txt").write_text("cpuinfo\n")
            (root / "uname.txt").write_text("uname\n")
            result = adapter.validate_guest_result(root, identity)
        self.assertTrue(result["comparison_groups"]["s114"]["comparison_usable"])
        self.assertEqual(len(result["comparison_groups"]["s114"]["roles_with_valid_timing"]), 5)

    def test_stride176_manifest_and_qemu_csv_follow_fixed_contract(self):
        manifest = adapter.fixed_manifest("memory-stride176-cycle-v1")
        self.assertEqual(adapter.validate_manifest(manifest), manifest)
        self.assertEqual(set(manifest["variants"]), {"scalar", "rocket", "saturn-x1"})
        result = adapter.validate_cycle_stdout(self.valid_stride_stdout(), manifest)
        self.assertEqual(result["row_count"], 35)
        self.assertEqual([row["n"] for row in result["rows"][:7]], ["1"] * 7)
        altered = manifest["measurement"]["csv_columns"]
        manifest["measurement"]["csv_columns"] = altered[:-1]
        with self.assertRaisesRegex(ValueError, "fixed"):
            adapter.validate_manifest(manifest)

    def test_stride176_smoke_is_single_historical_scalar_elf(self):
        manifest = adapter.fixed_manifest("memory-stride176-smoke-v1")
        self.assertEqual(adapter.validate_manifest(manifest), manifest)
        self.assertEqual(set(manifest["variants"]), {"scalar"})
        self.assertEqual(manifest["variants"]["scalar"]["elf_sha256"],
                         "db1e2edc417d9dbcd3d70151135ecf248110e4fe1dce0efc968201af669e9900")
        result = adapter.validate_cycle_stdout(self.valid_stride_stdout(), manifest)
        self.assertEqual(result["row_count"], 35)
        self.assertFalse(manifest["measurement"]["hardware_cycle_semantics_verified"])

    def test_direct_strided_boundary_fixed_contract_and_cycle_rows(self):
        manifest = adapter.fixed_manifest("direct-strided-boundary-v1")
        self.assertEqual(adapter.validate_manifest(manifest), manifest)
        self.assertEqual(set(manifest["variants"]),
                         {"scalar", "stock", "parent", "request2", "request0"})
        aliases = manifest["compiler"]["profile_aliases"]
        self.assertEqual(aliases["issue1"]["target"], "stock")
        self.assertEqual(aliases["issue1"]["elf_sha256"],
                         manifest["variants"]["stock"]["elf_sha256"])
        self.assertFalse(aliases["issue1"]["included_as_separate_role"])
        self.assertEqual(len(set(item["elf_sha256"]
                                 for item in manifest["variants"].values())), 5)

        prefix = manifest["correctness"]["prefix_lines"]
        rows = []
        for trial in range(manifest["measurement"]["trials_per_kernel"]):
            for kernel in manifest["measurement"]["kernels"]:
                raw, control = 1024 + trial, 128
                adjusted = raw - control
                rows.append(
                    f"{kernel},{trial},{trial & 1},256,{raw},{control},{adjusted},"
                    f"{raw / 256:.6f},{control / 256:.6f},{adjusted / 256:.6f}")
        stdout = "\n".join([*prefix, *rows]) + "\n"
        result = adapter.validate_cycle_stdout(stdout, manifest)
        self.assertEqual(result["row_count"], 30)
        self.assertTrue(result["raw_cycles_primary"])
        self.assertTrue(result["adjusted_cycles_diagnostic_only"])
        for invalid in ("\n".join([*prefix, *rows[:-1]]) + "\n",
                        stdout.replace("rw176_n8,0,0,256", "rw176_n16,0,0,256", 1)):
            with self.assertRaises(ValueError):
                adapter.validate_cycle_stdout(invalid, manifest)

    def test_direct_strided_generalization_heldout_contract_and_rows(self):
        manifest = adapter.fixed_manifest("direct-strided-generalization-v1")
        self.assertEqual(adapter.validate_manifest(manifest), manifest)
        self.assertEqual(set(manifest["variants"]),
                         {"scalar", "stock", "parent", "request2"})
        self.assertFalse(manifest["measurement"]["hardware_cycle_semantics_verified"])
        prefix = manifest["correctness"]["prefix_lines"]
        rows = []
        calls = manifest["measurement"]["calls_per_sample"]
        for trial in range(manifest["measurement"]["trials_per_kernel"]):
            for kernel in manifest["measurement"]["kernels"]:
                raw, control = 20000 + trial, 1000
                adjusted = raw - control
                rows.append(
                    f"{kernel},{trial},{trial & 1},{calls},{raw},{control},{adjusted},"
                    f"{raw / calls:.6f},{control / calls:.6f},{adjusted / calls:.6f}")
        stdout = "\n".join([*prefix, *rows]) + "\n"
        result = adapter.validate_cycle_stdout(stdout, manifest)
        self.assertEqual(result["row_count"], 45)
        self.assertTrue(result["raw_cycles_primary"])
        self.assertTrue(result["adjusted_cycles_diagnostic_only"])
        self.assertEqual(result["rows"][0]["kernel"], "stride64-one-n8")
        for invalid in ("\n".join([*prefix, *rows[:-1]]) + "\n",
                        stdout.replace("stride64-one-n8,0,0,128", "stride64-one-n16,0,0,128", 1),
                        stdout.replace(",128,20000,1000,19000,", ",128,20000,1000,18000,", 1)):
            with self.assertRaises(ValueError):
                adapter.validate_cycle_stdout(invalid, manifest)

    def test_direct_strided_entry_cost_sweep_contract_and_rows(self):
        manifest = adapter.fixed_manifest("direct-strided-entry-v1")
        self.assertEqual(adapter.validate_manifest(manifest), manifest)
        self.assertEqual(set(manifest["variants"]),
                         {"scalar", "stock", "parent", "entry2", "entry4", "entry8"})
        self.assertEqual(len({item["elf_sha256"]
                              for item in manifest["variants"].values()}), 6)
        self.assertFalse(manifest["measurement"]["hardware_cycle_semantics_verified"])
        for role, coefficient in (("entry2", 2), ("entry4", 4), ("entry8", 8)):
            self.assertIn(
                f"--param=riscv-saturn-direct-strided-entry-cost={coefficient}",
                manifest["variants"][role]["role_flags"])

        prefix = manifest["correctness"]["prefix_lines"]
        rows = []
        calls = manifest["measurement"]["calls_per_sample"]
        for trial in range(manifest["measurement"]["trials_per_kernel"]):
            for kernel in manifest["measurement"]["kernels"]:
                raw, control = 30000 + trial, 1024
                adjusted = raw - control
                rows.append(
                    f"{kernel},{trial},{trial & 1},{calls},{raw},{control},{adjusted},"
                    f"{raw / calls:.6f},{control / calls:.6f},{adjusted / calls:.6f}")
        result = adapter.validate_cycle_stdout("\n".join([*prefix, *rows]) + "\n", manifest)
        self.assertEqual(result["row_count"], 45)
        self.assertTrue(result["raw_cycles_primary"])
        self.assertTrue(result["adjusted_cycles_diagnostic_only"])
        self.assertEqual(result["rows"][0]["kernel"], "stride64-one-n8")
        with self.assertRaises(ValueError):
            adapter.validate_cycle_stdout("\n".join([*prefix, *rows[:-1]]) + "\n", manifest)

    def test_direct_strided_entry_holdout_contract_source_and_rows(self):
        manifest = adapter.fixed_manifest("direct-strided-entry-holdout-v1")
        self.assertEqual(adapter.validate_manifest(manifest), manifest)
        self.assertEqual(set(manifest["variants"]), {"scalar", "parent", "entry8"})
        self.assertEqual(len({item["elf_sha256"]
                              for item in manifest["variants"].values()}), 3)
        self.assertEqual(manifest["compiler"]["stock_alias"]["matches"], "parent")
        self.assertFalse(manifest["measurement"]["hardware_cycle_semantics_verified"])
        prefix = manifest["correctness"]["prefix_lines"]
        rows = []
        calls = manifest["measurement"]["calls_per_sample"]
        for trial in range(manifest["measurement"]["trials_per_kernel"]):
            for kernel in manifest["measurement"]["kernels"]:
                raw, control = 30000 + trial, 1024
                adjusted = raw - control
                rows.append(
                    f"{kernel},{trial},{trial & 1},{calls},{raw},{control},{adjusted},"
                    f"{raw / calls:.6f},{control / calls:.6f},{adjusted / calls:.6f}")
        stdout = "\n".join([*prefix, *rows]) + "\n"
        result = adapter.validate_cycle_stdout(stdout, manifest)
        self.assertEqual(result["row_count"], 20)
        self.assertTrue(result["raw_cycles_primary"])
        self.assertTrue(result["adjusted_cycles_diagnostic_only"])
        self.assertEqual(result["rows"][0]["kernel"], "direct_store_n24")
        for invalid in (
                "\n".join([*prefix, *rows[:-1]]) + "\n",
                stdout.replace("rw176_n24,0,0,128", "rw176_n48,0,0,128", 1),
                stdout.replace(",128,30000,1024,28976,", ",128,30000,1024,28975,", 1)):
            with self.assertRaises(ValueError):
                adapter.validate_cycle_stdout(invalid, manifest)

        manifest_path = adapter.MANIFEST_PATHS["direct-strided-entry-holdout-v1"]
        self.assertEqual(adapter.sha256(manifest_path),
                         adapter.sha256(Path(__file__).parents[1]
                                        / "direct-strided-entry-holdout-v1.json"))
        source_path = Path(__file__).parents[2] / "compiler_kernels_c" \
            / "direct_strided_entry_holdout_v1" / "kernels.c"
        self.assertEqual(adapter.sha256(source_path), manifest["source"]["kernels_sha256"])
        changed = dict(manifest)
        changed["source"] = dict(manifest["source"])
        changed["source"]["kernels_sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "fixed generic C contract"):
            adapter.validate_manifest(changed)

    def test_comprehensive_v2_load_request_boundary_contract(self):
        workload = "comprehensive-v2-direct-strided-load-request-v1"
        manifest = adapter.fixed_manifest(workload)
        self.assertEqual(adapter.validate_manifest(manifest), manifest)
        self.assertEqual(set(manifest["variants"]),
                         {"integrated_v2", "chia_load_request_2"})
        self.assertEqual(manifest["variants"]["integrated_v2"]["elf_sha256"],
                         "0b4d25a47ea428f0dc2a7eb85a577b1ad9821a5a2f564c20cb899dfc7b4ce556")
        self.assertEqual(manifest["variants"]["chia_load_request_2"]["elf_sha256"],
                         "5f3da1d9264d3b46491d10c324d7af581a12bbb9cf49d3b552d52d2b888b1680")
        self.assertFalse(manifest["measurement"]["hardware_cycle_semantics_verified"])
        self.assertIn(workload, adapter.LOCKED_ROOTFS_OVERLAY_WORKLOADS)
        self.assertIn(workload, adapter.MANIFEST_PATHS)

        prefix = manifest["correctness"]["prefix_lines"]
        calls = manifest["measurement"]["calls_per_sample"]
        rows = []
        for trial in range(manifest["measurement"]["trials_per_kernel"]):
            for kernel in manifest["measurement"]["kernels"]:
                raw, control = 32000 + trial, 1024
                adjusted = raw - control
                rows.append(
                    f"{kernel},{trial},{trial & 1},{calls},{raw},{control},{adjusted},"
                    f"{raw / calls:.6f},{control / calls:.6f},{adjusted / calls:.6f}")
        parsed = adapter.validate_cycle_stdout("\n".join([*prefix, *rows]) + "\n", manifest)
        self.assertEqual(parsed["row_count"], 20)
        self.assertEqual(parsed["rows"][0]["kernel"], "direct_store_n24")
        changed = dict(manifest)
        changed["variants"] = dict(manifest["variants"])
        changed["variants"]["chia_load_request_2"] = dict(
            manifest["variants"]["chia_load_request_2"])
        changed["variants"]["chia_load_request_2"]["elf_sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "fixed generic C contract"):
            adapter.validate_manifest(changed)

    def test_direct_strided_entry16_scale_gate_and_rows(self):
        manifest = adapter.fixed_manifest("direct-strided-entry16-eval-v1")
        self.assertEqual(adapter.validate_manifest(manifest), manifest)
        self.assertEqual(set(manifest["variants"]), {"parent", "entry8", "entry16"})
        self.assertEqual(len({item["elf_sha256"]
                              for item in manifest["variants"].values()}), 3)
        scale_contract = manifest["measurement"]["counter_scale"]
        prefix = manifest["correctness"]["prefix_lines"]

        def scale_lines(cycles, status):
            iterations = scale_contract["iterations"]
            checksums = scale_contract["expected_checksums"]
            ratio2 = cycles[1] / cycles[0]
            ratio4 = cycles[2] / cycles[0]
            return [
                f"COUNTER_SCALE|iters={n}|cycles={cycle}|checksum={checksum}"
                for n, cycle, checksum in zip(iterations, cycles, checksums, strict=True)
            ] + [f"COUNTER_SCALE_SUMMARY|ratio2={ratio2:.6f}|ratio4={ratio4:.6f}|status={status}",
                 f"COUNTER_GATE|{'pass' if status == 'pass' else 'fail'}|"
                 f"timing={'enabled' if status == 'pass' else 'not-run'}"]

        rows = []
        calls = manifest["measurement"]["calls_per_sample"]
        for trial in range(manifest["measurement"]["trials_per_kernel"]):
            for kernel in manifest["measurement"]["kernels"]:
                raw, control = 30000 + trial, 1024
                adjusted = raw - control
                rows.append(
                    f"{kernel},{trial},{trial & 1},{calls},{raw},{control},{adjusted},"
                    f"{raw / calls:.6f},{control / calls:.6f},{adjusted / calls:.6f}")
        passing = "\n".join([prefix[0], *scale_lines([100000, 200000, 400000], "pass"),
                               *prefix[1:], *rows]) + "\n"
        result = adapter.validate_cycle_stdout(passing, manifest)
        self.assertEqual(result["row_count"], 30)
        self.assertTrue(result["raw_cycles_primary"])
        self.assertEqual(result["rows"][0]["kernel"], "direct_store_n24")

        failed = "\n".join([prefix[0], *scale_lines([100000, 100000, 100000], "fail"),
                              *prefix[1:-1]]) + "\n"
        result = adapter.validate_cycle_stdout(failed, manifest)
        self.assertTrue(result["correctness_passed"])
        self.assertFalse(result["timing_valid"])
        self.assertEqual(result["row_count"], 0)
        for invalid in (
                passing.replace("checksum=1618265a55efddef", "checksum=0000000000000000", 1),
                passing.replace("COUNTER_GATE|pass|timing=enabled",
                                "COUNTER_GATE|fail|timing=not-run", 1),
                failed + "kernel,trial,order,repetitions,raw_cycles,control_cycles,"
                         "adjusted_cycles,raw_cycles_per_call,control_cycles_per_call,"
                         "adjusted_cycles_per_call\n"):
            with self.assertRaises(ValueError):
                adapter.validate_cycle_stdout(invalid, manifest)

        source_root = Path(__file__).parents[2] / "compiler_kernels_c" \
            / "direct_strided_entry16_eval_v1"
        self.assertEqual(adapter.sha256(source_root / "bench.c"),
                         manifest["source"]["bench_sha256"])
        self.assertEqual(adapter.sha256(source_root / "kernels.c"),
                         manifest["source"]["kernels_sha256"])

    def test_strided_memory_interaction_fixed_profiles_and_stdout(self):
        workload = "comprehensive-v2-strided-memory-interaction-v1"
        manifest = adapter.fixed_manifest(workload)
        self.assertEqual(adapter.validate_manifest(manifest), manifest)
        self.assertEqual(set(manifest["variants"]),
                         {"v2", "load2", "store0", "load2_store0"})
        self.assertIn(workload, adapter.LOCKED_ROOTFS_OVERLAY_WORKLOADS)
        self.assertEqual(manifest["measurement"]["role_order_by_sample"]["0"],
                         ["v2", "load2", "store0", "load2_store0"])
        self.assertEqual(manifest["measurement"]["role_order_by_sample"]["1"],
                         ["load2_store0", "store0", "load2", "v2"])
        prefix = manifest["correctness"]["prefix_lines"]
        calls = manifest["measurement"]["calls_per_sample"]
        rows = []
        for trial in range(manifest["measurement"]["trials_per_kernel"]):
            for kernel in manifest["measurement"]["kernels"]:
                raw, control = 30000 + trial, 1024
                adjusted = raw - control
                rows.append(
                    f"{kernel},{trial},{trial & 1},{calls},{raw},{control},{adjusted},"
                    f"{raw / calls:.6f},{control / calls:.6f},{adjusted / calls:.6f}")
        parsed = adapter.validate_cycle_stdout("\n".join([*prefix, *rows]) + "\n",
                                               manifest)
        self.assertEqual(parsed["row_count"], 20)
        self.assertTrue(parsed["correctness_passed"])
        self.assertFalse(parsed["timing_valid"])
        for invalid in (
                "\n".join([*prefix[:-2], *rows]) + "\n",
                "\n".join([*prefix, *rows[:-1]]) + "\n",
                "\n".join([*prefix, *rows, *rows[-1:]]) + "\n"):
            with self.assertRaises(ValueError):
                adapter.validate_cycle_stdout(invalid, manifest)

    def test_verify_image_binds_overlay_and_accepted_bootbinary(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            stage = root / "stage"
            stage.mkdir()
            plan_path = stage / "plan.json"
            plan_path.write_text("{}\n")
            expected_overlay = b"reviewed overlay bytes"
            expected_second_overlay = b"second overlay bytes"
            rootfs, bootbinary = root / "rootfs.ext4", root / "boot.bin"
            rootfs.write_bytes(b"rootfs artifact")
            bootbinary.write_bytes(b"accepted boot artifact")
            (root / "other-boot.bin").write_bytes(b"different boot artifact")
            plan = {"image_id": "f" * 64,
                    "expected_bootbinary_sha256": adapter.sha256(bootbinary),
                    "runtime_sha256": "2" * 64,
                    "overlay_sha256": {"root/saturn-generic-c/run.sh":
                                        hashlib.sha256(expected_overlay).hexdigest(),
                                       "root/saturn-generic-c/rvv-probe":
                                        hashlib.sha256(expected_second_overlay).hexdigest()}}
            extracted = []

            def dump_overlay(command, **kwargs):
                parts = command[2].split()
                destination = Path(parts[-1])
                extracted.append(destination)
                payload = expected_overlay if parts[2].endswith("run.sh") else expected_second_overlay
                destination.write_bytes(payload)
                destination.chmod(0o500)
                return mock.Mock(returncode=0)

            with mock.patch.object(adapter, "verify_stage", return_value=plan), \
                 mock.patch.object(adapter.subprocess, "run", side_effect=dump_overlay):
                receipt = adapter.verify_image(stage, rootfs, bootbinary)
            self.assertEqual(receipt["plan_sha256"], adapter.sha256(plan_path))
            self.assertEqual(receipt["bootbinary_sha256"], plan["expected_bootbinary_sha256"])
            self.assertEqual(receipt["overlay_sha256"], plan["overlay_sha256"])
            self.assertEqual(len(set(extracted)), 2)

            with mock.patch.object(adapter, "verify_stage", return_value=plan), \
                 mock.patch.object(adapter.subprocess, "run", side_effect=dump_overlay):
                with self.assertRaisesRegex(ValueError, "accepted bootbinary"):
                    adapter.verify_image(stage, rootfs, root / "other-boot.bin")

    def test_descriptor_artifact_paths_bind_exact_image_from_workload_root(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            workload_name = "saturn-generic-c-" + "a" * 24
            workloads = root / "deploy/workloads"
            descriptor = workloads / (workload_name + ".json")
            resolution_base = workloads / workload_name
            resolution_base.mkdir(parents=True)
            rootfs = root / "chipyard/software/firemarshal/images/firechip" / (workload_name + ".img")
            bootbinary = root / "chipyard/software/firemarshal/images/firechip/br-base/br-base-bin"
            rootfs.parent.mkdir(parents=True)
            bootbinary.parent.mkdir(parents=True)
            rootfs.write_bytes(b"stage rootfs")
            bootbinary.write_bytes(b"accepted bootbinary")
            installed = {"benchmark_name": workload_name, "workloads": [],
                         "common_rootfs": "wrong.img", "common_bootbinary": "wrong-bin",
                         "unrelated": "preserved"}
            original_bytes = (json.dumps(installed, indent=2) + "\n").encode()
            descriptor.write_bytes(original_bytes)
            image = {"schema_version": 1, "image_id": "a" * 64,
                     "rootfs": str(rootfs), "rootfs_sha256": adapter.sha256(rootfs),
                     "bootbinary": str(bootbinary),
                     "bootbinary_sha256": adapter.sha256(bootbinary)}
            receipt_path = root / "descriptor-artifact-paths.json"
            receipt = adapter.bind_installed_descriptor_artifacts(
                descriptor, resolution_base, image, receipt_path,
                "b" * 64, "c" * 64)
            updated = json.loads(descriptor.read_text())
            self.assertEqual(updated["unrelated"], "preserved")
            for key, field in (("common_rootfs", "rootfs"),
                               ("common_bootbinary", "bootbinary")):
                resolved = (resolution_base / updated[key]).resolve()
                self.assertEqual(resolved, Path(image[field]).resolve())
                self.assertEqual(adapter.sha256(resolved), image[field + "_sha256"])
            self.assertEqual(receipt["descriptor_before_sha256"],
                             hashlib.sha256(original_bytes).hexdigest())
            self.assertEqual(json.loads(receipt_path.read_text()), receipt)

            before = adapter.sha256(descriptor)
            bad_image = dict(image, rootfs_sha256="0" * 64)
            with self.assertRaisesRegex(ValueError, "artifact changed"):
                adapter.bind_installed_descriptor_artifacts(
                    descriptor, resolution_base, bad_image, root / "bad-receipt.json",
                    "b" * 64, "c" * 64)
            self.assertEqual(adapter.sha256(descriptor), before)

    def test_locked_rootfs_image_receipt_accepts_only_bound_builder_provenance(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            directory = root / "stage"
            directory.mkdir()
            workload_name = "saturn-generic-c-" + "a" * 24
            base = root / "chipyard/software/firemarshal/images/firechip/br-base/br-base.img"
            base.parent.mkdir(parents=True)
            base.write_bytes(b"accepted rootfs")
            rootfs = directory / "firemarshal-images" / workload_name / (workload_name + ".img")
            rootfs.parent.mkdir(parents=True)
            rootfs.write_bytes(b"overlay image")
            bootbinary = root / "chipyard/software/firemarshal/images/firechip/br-base/br-base-bin"
            bootbinary.parent.mkdir(parents=True, exist_ok=True)
            bootbinary.write_bytes(b"accepted bootbinary")
            plan = {"name": workload_name, "image_build_mode": "locked-rootfs-overlay-v1",
                    "image_builder_sha256": "1" * 64,
                    "locked_base_rootfs_sha256": adapter.sha256(base)}
            verified = {"schema_version": 1, "image_id": "2" * 64,
                        "plan_sha256": "3" * 64, "rootfs": str(rootfs),
                        "rootfs_sha256": adapter.sha256(rootfs),
                        "bootbinary": str(bootbinary),
                        "bootbinary_sha256": adapter.sha256(bootbinary),
                        "runtime_sha256": "4" * 64, "overlay_sha256": {}}
            firemarshal_root = str(base.resolve().parents[3])
            firemarshal_head = "5" * 40
            graph = {"requested_target": str(rootfs),
                     "target_file_dependencies": sorted((str(base.resolve()),
                                                          str(directory / "workload.json"))),
                     "target_task_dependencies": [],
                     "overlay_calc_dependencies": ["calc_" + workload_name + "_dep"],
                     "overlay_path": str(directory / "overlay"),
                     "overlay_file_list_is_absent": True,
                     "unreferenced_task_names": ["build_busybox"],
                     "accepted_base_is_input_only": True,
                     "accepted_base_is_build_target": False}
            image = dict(verified, construction={
                "mode": "locked-rootfs-overlay-v1",
                "firemarshal_root": firemarshal_root,
                "firemarshal_head": firemarshal_head,
                "builder_sha256": plan["image_builder_sha256"],
                "base_rootfs_sha256_before": plan["locked_base_rootfs_sha256"],
                "base_rootfs_sha256_after": plan["locked_base_rootfs_sha256"],
                "action_graph": graph})
            site = {"chipyard_root": str(root / "chipyard"),
                    "artifacts": {"base_rootfs": {"path": str(base)}}}
            with mock.patch.object(adapter.subprocess, "check_output",
                                   return_value=firemarshal_head):
                adapter.validate_image_receipt_construction(
                    image, verified, plan, directory, site)
                bad_graph = json.loads(json.dumps(image))
                bad_graph["construction"]["action_graph"]["target_task_dependencies"] = ["br-base.img"]
                with self.assertRaisesRegex(ValueError, "action graph"):
                    adapter.validate_image_receipt_construction(
                        bad_graph, verified, plan, directory, site)
                extra = dict(image, unbound_extra="unexpected")
                with self.assertRaisesRegex(ValueError, "unexpected fields"):
                    adapter.validate_image_receipt_construction(
                        extra, verified, plan, directory, site)

    def test_generic_guard_wraps_infrasetup_and_runworkload_with_lease(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            stage = root / "stage"
            stage.mkdir()
            worker = "i-06397d31ea48ce801"
            platform_sha = "b" * 64
            identity = {"workload_id": "memory-stride176-cycle-v1",
                        "platform_sha256": platform_sha, "sample": 0}
            stage_name = "saturn-generic-c-" + "f" * 24
            plan = {"schema": "saturn-generic-c-stage-v1", "state": "staged-only-not-constructed",
                    "image_id": "f" * 64, "name": stage_name,
                    "identity": identity, "worker_id": worker,
                    "platform_path": "/private/platform-lock.json",
                    "expected_bootbinary_sha256": "c" * 64,
                    "runtime_sha256": "2" * 64}
            plan_path = stage / "plan.json"
            plan_path.write_text(json.dumps(plan, indent=2) + "\n")
            rootfs, accepted_bootbinary = root / "rootfs.ext4", root / "base-boot.bin"
            workload_bootbinary = root / "images" / stage_name / (stage_name + "-bin")
            workload_bootbinary.parent.mkdir(parents=True)
            rootfs.write_bytes(b"rootfs")
            accepted_bootbinary.write_bytes(b"accepted boot bytes")
            workload_bootbinary.write_bytes(b"accepted boot bytes")
            image = {"image_id": plan["image_id"], "plan_sha256": adapter.sha256(plan_path),
                     "runtime_sha256": plan["runtime_sha256"],
                     "rootfs": str(rootfs), "rootfs_sha256": adapter.sha256(rootfs),
                     "bootbinary": str(workload_bootbinary),
                     "bootbinary_sha256": adapter.sha256(workload_bootbinary)}
            image_path = stage / "image-receipt.json"
            image_path.write_text(json.dumps(image))
            plan["expected_bootbinary_sha256"] = adapter.sha256(accepted_bootbinary)
            plan_path.write_text(json.dumps(plan, indent=2) + "\n")
            image["plan_sha256"] = adapter.sha256(plan_path)
            image_path.write_text(json.dumps(image))
            checked = time.time()
            preflight = {"read_only": True, "reservation_held_after_check": False,
                         "platform_sha256": platform_sha, "checked_at": checked,
                         "worker": {"idle": True, "instance_id": worker,
                                    "agfi": adapter.AGFI, "driver_sha256": adapter.DRIVER_SHA}}
            (stage / "preflight.json").write_text(json.dumps(preflight))
            chipyard = root / "chipyard"
            workload_dir = chipyard / "sims/firesim/deploy/workloads"
            installed_dir = workload_dir / plan["name"]
            installed_dir.mkdir(parents=True)
            installed = {"benchmark_name": plan["name"], "workloads": [],
                         "common_rootfs": str(rootfs),
                         "common_bootbinary": str(workload_bootbinary)}
            (workload_dir / (plan["name"] + ".json")).write_text(json.dumps(installed))
            site = {"worker_id": worker, "chipyard_root": str(chipyard),
                    "ssh_key": "/private/key", "known_hosts": "/private/known_hosts",
                    "worker_ip": "192.0.2.10"}

            class Lease:
                def __init__(self):
                    self.stdout = io.StringIO("SATURN_GENERIC_C_LEASE\n")
                    self.stdin = io.StringIO()
                def poll(self): return None
                def wait(self, timeout=None): return 0
                def terminate(self): pass

            with mock.patch.object(adapter, "verify_stage", return_value=plan), \
                 mock.patch.object(adapter, "verify_platform", return_value=site), \
                 mock.patch.object(adapter.subprocess, "Popen", side_effect=lambda *args, **kwargs: Lease()), \
                 mock.patch.object(adapter.subprocess, "run") as remote_check:
                with adapter.generic_guard(stage, "infrasetup"):
                    pass
                self.assertEqual(json.loads((stage / "infrasetup-completion.json").read_text())["returncode"], 0)
                image["bootbinary"] = str(accepted_bootbinary)
                image_path.write_text(json.dumps(image))
                with self.assertRaisesRegex(ValueError, "different bootbinary"):
                    with adapter.generic_guard(stage, "runworkload"):
                        pass
                image["bootbinary"] = str(workload_bootbinary)
                image_path.write_text(json.dumps(image))
                with adapter.generic_guard(stage, "runworkload"):
                    pass
                self.assertEqual(json.loads((stage / "runworkload-completion.json").read_text())["returncode"], 0)
                self.assertEqual(remote_check.call_count, 2)

    def test_bundle_rejects_extra_members_before_elf_audit(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "manifest.json").write_text(json.dumps(adapter.fixed_manifest()))
            (root / "unexpected").write_text("x")
            with self.assertRaisesRegex(ValueError, "members"):
                adapter.verify_bundle(root)

    def test_tracerv_transport_fixed_manifest_and_test_output(self):
        manifest = adapter.fixed_manifest("tracerv-transport-smoke-v1")
        self.assertEqual(set(manifest["variants"]), {"probe"})
        trace = manifest["trace_transport"]
        pcs = [int(trace["linked_symbol_addresses"][name], 0)
               for name in trace["expected_pc_symbols"]]

        def beat(cycle, pc_words):
            words = [cycle, *pc_words]
            words.extend([0] * (8 - len(words)))
            return "".join(f"{word:016x}" for word in reversed(words))

        records = []
        for offset in range(0, len(pcs), 7):
            records.append(beat(100 + offset,
                                [(1 << 63) | pc for pc in pcs[offset:offset + 7]]))
        # This is the exact multi-name form emitted by the pinned FireSim
        # ClockInfo::file_header() for the single-core F2 target.
        header = ("# Clock Domain: uart_clock,clock_1000.0MHz,harnessbinder_clock,"
                  "reference, Relative Frequency: 1/1 of Base Clock")
        text = header + "\n" + "\n".join(records) + "\n"
        result = adapter.validate_tracerv_test_output(text, manifest)
        self.assertEqual(result["status"], "retired-pc-sequence-passed")
        self.assertEqual(result["valid_pc_count"], len(pcs))
        self.assertEqual(result["trace_sha256"], hashlib.sha256(text.encode()).hexdigest())
        padded = header + "\n" + "\n".join(records + [beat(0, []), beat(0, [])]) + "\n"
        padded_result = adapter.validate_tracerv_test_output(padded, manifest)
        self.assertEqual(padded_result["status"], "retired-pc-sequence-passed")
        self.assertEqual(padded_result["valid_pc_count"], len(pcs))
        with self.assertRaisesRegex(ValueError, "clock-domain header"):
            adapter.validate_tracerv_test_output(
                text.replace("clock_1000.0MHz", "", 1), manifest)

        # Selector 2 registers the PC match and gates the stream with the old
        # registered state. The trigger-call instruction arms capture but is
        # itself omitted; the next retired PC is the first probe instruction.
        call_pc = int(trace["linked_symbol_addresses"]["trace_call"], 0)
        end_pc = int(trace["linked_symbol_addresses"][trace["end_symbol"]], 0)
        capture_enabled = False
        captured = []
        for pc in [call_pc, *pcs, end_pc + 4]:
            old_enabled = capture_enabled
            if old_enabled:
                captured.append(pc)
            if pc == call_pc:
                capture_enabled = True
            elif pc == end_pc and capture_enabled:
                capture_enabled = False
        self.assertEqual(captured, pcs)
        self.assertNotIn(call_pc, captured)

        bad_records = list(records)
        bad_records[0] = bad_records[0][:-1]
        with self.assertRaisesRegex(ValueError, "malformed or truncated"):
            adapter.validate_tracerv_test_output(header + "\n" + "\n".join(bad_records) + "\n", manifest)
        with self.assertRaisesRegex(ValueError, "noncanonical line framing"):
            adapter.validate_tracerv_test_output(text.replace("\n", "\r\n"), manifest)
        with self.assertRaisesRegex(ValueError, "noncanonical line framing"):
            adapter.validate_tracerv_test_output(text.rstrip("\n"), manifest)
        missing = pcs[:5] + pcs[6:]
        missing_records = [beat(200 + offset,
                                [(1 << 63) | pc for pc in missing[offset:offset + 7]])
                           for offset in range(0, len(missing), 7)]
        with self.assertRaisesRegex(ValueError, "exact trigger-bounded path"):
            adapter.validate_tracerv_test_output(
                header + "\n" + "\n".join(missing_records) + "\n", manifest)
        duplicated = pcs + [pcs[0]]
        duplicate_records = [beat(300, [(1 << 63) | pc for pc in duplicated[:7]]),
                             beat(301, [(1 << 63) | pc for pc in duplicated[7:]])]
        with self.assertRaisesRegex(ValueError, "exact trigger-bounded path"):
            adapter.validate_tracerv_test_output(
                header + "\n" + "\n".join(duplicate_records) + "\n", manifest)
        forbidden_pc = int(trace["linked_symbol_addresses"]["trace_forbidden_fallthrough_one"], 0)
        forbidden_records = [beat(400, [(1 << 63) | pc for pc in [forbidden_pc, *pcs[:6]]]),
                             beat(401, [(1 << 63) | pc for pc in pcs[6:]])]
        with self.assertRaisesRegex(ValueError, "forbidden branch fallthrough"):
            adapter.validate_tracerv_test_output(
                header + "\n" + "\n".join(forbidden_records) + "\n", manifest)
        call_pc = int(trace["linked_symbol_addresses"]["trace_call"], 0)
        includes_trigger = [call_pc, *pcs]
        trigger_records = [beat(500 + offset,
                                [(1 << 63) | pc for pc in includes_trigger[offset:offset + 7]])
                           for offset in range(0, len(includes_trigger), 7)]
        with self.assertRaisesRegex(ValueError, "arming trigger"):
            adapter.validate_tracerv_test_output(
                header + "\n" + "\n".join(trigger_records) + "\n", manifest)

    def test_trace_probe_elf_hash_and_source_hash_are_frozen(self):
        manifest = adapter.fixed_manifest("tracerv-transport-smoke-v1")
        self.assertEqual(manifest["source"]["assembly_sha256"],
                         "8a534d0bf205249354f266d0fa5c632f71f03c1645960a0c716e36932a7ae84e")
        self.assertEqual(manifest["variants"]["probe"]["elf_sha256"],
                         "63db2d1f5e6f3ee21890529911f8b9a0c6aa619fa0de87e67fec4099491e1787")
        trace = manifest["trace_transport"]
        self.assertEqual(trace["selector"], 2)
        self.assertEqual(trace["output_format"], 0)
        self.assertEqual(trace["plusarg_passthrough"], "+trace-test-output")

    def test_trace_capture_path_rejects_symlink_components(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            actual = root / "private"
            actual.mkdir(mode=0o700)
            link = root / "link"
            link.symlink_to(actual, target_is_directory=True)
            with self.assertRaisesRegex(ValueError, "cannot traverse symlinks"):
                adapter._reject_symlink_components(link / "trace.txt")
            adapter._reject_symlink_components(actual / "trace.txt")

    def test_trace_smoke_stage_enables_only_stage_local_tracing(self):
        import yaml
        manifest = adapter.fixed_manifest("tracerv-transport-smoke-v1")
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            bundle = root / "bundle"
            (bundle / "programs").mkdir(parents=True)
            (bundle / "manifest.json").write_text(json.dumps(manifest))
            (bundle / "programs/trace_probe").write_bytes(b"fixed probe")
            chipyard = root / "chipyard"
            chia = root / "chia_262"
            runtime_policy = chia / "chia/firesim/runtime_policy.py"
            runtime_policy.parent.mkdir(parents=True)
            runtime_policy.write_text("# fixed policy\n")
            runtime = root / "runtime-template.yaml"
            runtime.write_text(yaml.safe_dump({"run_farm": {}, "metasimulation": {},
                                               "target_config": {}, "workload": {}}))
            boot, probe, driver = root / "boot.bin", root / "rvv-probe", root / "driver.tar"
            boot.write_bytes(b"accepted boot")
            probe.write_bytes(b"RVV probe")
            driver.write_bytes(b"driver archive")
            native = root / "native-adapter.py"
            native.write_text("'config_runtime_saturn_gate.yaml'\n'config_hwdb.yaml'\n"
                              "system_known_hosts='/home/ubuntu/.ssh/known_hosts'\n"
                              'FIRESIM_DIR = "/home/ray/firesim"\n'
                              'DEPLOY_DIR = f"{FIRESIM_DIR}/deploy"\n')
            site = {"worker_id": "i-06397d31ea48ce801", "chipyard_root": str(chipyard),
                    "worker_ip": "192.0.2.10", "known_hosts": str(root / "known_hosts"),
                    "artifacts": {"driver": {"sha256": adapter.DRIVER_SHA},
                        "base_bootbinary": {"path": str(boot), "sha256": adapter.sha256(boot)},
                        "runtime_template": {"path": str(runtime)}, "rvv_probe": {"path": str(probe)},
                        "driver_bundle": {"path": str(driver)},
                        "native_manager_adapter": {"path": str(native)}}}
            platform = root / "platform.json"
            platform.write_text("{}\n")
            receipt = {"schema": "saturn-generic-c-intake-v1",
                       "workload_id": manifest["workload_id"],
                       "manifest_sha256": adapter.sha256(bundle / "manifest.json"),
                       "elf_sha256": {name: item["elf_sha256"]
                                      for name, item in manifest["variants"].items()}}
            with mock.patch.object(adapter, "verify_bundle", return_value=receipt), \
                 mock.patch.object(adapter, "verify_platform", return_value=site):
                plan = adapter.stage(bundle, platform, root / "stage", sample=7)
                verified = adapter.verify_stage(root / "stage")
                self.assertEqual(verified["trace_transport"], manifest["trace_transport"])
            staged_runtime = yaml.safe_load((root / "stage/config_runtime.yaml").read_text())
            self.assertEqual(staged_runtime["tracing"], {
                "enable": True, "selector": "2", "start": "0x100b0",
                "end": "0x100b4", "output_format": "0"})
            self.assertEqual(staged_runtime["target_config"]["plusarg_passthrough"],
                             "+trace-test-output")
            self.assertIsNotNone(plan["trace_transport"])
            self.assertEqual(plan["runtime_sha256"], adapter.sha256(root / "stage/config_runtime.yaml"))
            self.assertIn(plan["name"], adapter.stage_workload_allowlist(
                manifest["workload_id"], plan["name"]))
            self.assertNotEqual(plan["name"], adapter.RETAINED_GENERIC_WORKLOAD)

            trace_spec = manifest["trace_transport"]
            trace_pcs = [int(trace_spec["linked_symbol_addresses"][name], 0)
                         for name in trace_spec["expected_pc_symbols"]]
            trace_words = [100, *((1 << 63) | pc for pc in trace_pcs[:7])]
            trace_words.extend([0] * (8 - len(trace_words)))
            trace_line = "".join(f"{word:016x}" for word in reversed(trace_words))
            trace_words_2 = [107, *((1 << 63) | pc for pc in trace_pcs[7:])]
            trace_words_2.extend([0] * (8 - len(trace_words_2)))
            trace_line_2 = "".join(f"{word:016x}" for word in reversed(trace_words_2))
            trace_bytes = ("# Clock Domain: tile, Relative Frequency: 1/1 of Base Clock\n"
                           + trace_line + "\n" + trace_line_2 + "\n").encode("ascii")
            (root / "stage/image-receipt.json").write_text(json.dumps({"image_id": plan["image_id"]}))
            started = {"image_id": plan["image_id"], "worker_id": plan["worker_id"],
                       "started_at": 1000.0}
            completion = {"image_id": plan["image_id"], "task": "runworkload",
                          "returncode": 0, "worker_lease_held": True, "finished_at": 1010.0}
            (root / "stage/runworkload.started.json").write_text(json.dumps(started))
            (root / "stage/runworkload-completion.json").write_text(json.dumps(completion))
            private_dir = root / "private-output"
            private_dir.mkdir(mode=0o700)

            def fake_capture(command, **kwargs):
                self.assertIn("flock -n /home/ubuntu/rocket-runtime.lock", command[-1])
                self.assertIn("TRACEFILE-C0", command[-1])
                self.assertNotIn("TRACEFILE*", command[-1])
                kwargs["stdout"].write(trace_bytes)
                return adapter.subprocess.CompletedProcess(command, 0)

            with mock.patch.object(adapter, "verify_bundle", return_value=receipt), \
                 mock.patch.object(adapter, "verify_platform", return_value=site), \
                 mock.patch.object(adapter, "_ssh_args", return_value=["ssh", "worker"]), \
                 mock.patch.object(adapter.subprocess, "run", side_effect=fake_capture):
                capture = adapter.collect_tracerv_capture(
                    root / "stage", private_dir / "trace-test-output.txt")
            self.assertEqual(capture["status"], "validated")
            self.assertEqual(capture["validation"]["status"], "retired-pc-sequence-passed")
            self.assertEqual(capture["trace_sha256"], hashlib.sha256(trace_bytes).hexdigest())

            staged_runtime["tracing"]["output_format"] = "1"
            runtime_path = root / "stage/config_runtime.yaml"
            runtime_path.write_text(yaml.safe_dump(staged_runtime, sort_keys=False))
            plan["runtime_sha256"] = adapter.sha256(runtime_path)
            (root / "stage/plan.json").write_text(json.dumps(plan, indent=2) + "\n")
            with mock.patch.object(adapter, "verify_bundle", return_value=receipt), \
                 mock.patch.object(adapter, "verify_platform", return_value=site):
                with self.assertRaisesRegex(ValueError, "trace stage runtime"):
                    adapter.verify_stage(root / "stage")

    def test_static_elf_verifier_checks_arch_and_dynamic_segment(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "fake.elf"
            data = bytearray(160)
            data[:6] = b"\x7fELF\x02\x01"
            data[16:18] = (2).to_bytes(2, "little")
            data[18:20] = (243).to_bytes(2, "little")
            data[32:40] = (64).to_bytes(8, "little")
            data[54:56] = (56).to_bytes(2, "little")
            data[56:58] = (1).to_bytes(2, "little")
            data[64:68] = (1).to_bytes(4, "little")
            path.write_bytes(data)
            adapter.verify_static_riscv64_elf(path)
            data[64:68] = (3).to_bytes(4, "little")
            path.write_bytes(data)
            with self.assertRaisesRegex(ValueError, "static"):
                adapter.verify_static_riscv64_elf(path)

    def test_execution_validates_staged_plan_receipt_and_postflight(self):
        manifest = adapter.fixed_manifest("memory-stride176-cycle-v1")
        worker = "i-06397d31ea48ce801"
        platform_sha = "b" * 64
        probe_sha = "a" * 64
        identity = {"schema": "saturn-generic-c-run-v1", "workload_id": manifest["workload_id"],
                    "manifest_sha256": "d" * 64, "platform_sha256": platform_sha,
                    "worker_id": worker, "agfi": adapter.AGFI,
                    "driver_sha256": adapter.DRIVER_SHA, "vlen_bits": 256, "dlen_bits": 128,
                    "sample": 0, "nonce": "synthetic-test"}
        stage_name = "saturn-generic-c-" + "f" * 24
        plan = {"schema": "saturn-generic-c-stage-v1", "state": "staged-only-not-constructed",
                "image_id": "f" * 64, "name": stage_name,
                "identity": identity,
                "bundle": {"schema": "saturn-generic-c-intake-v1",
                    "workload_id": manifest["workload_id"], "manifest_sha256": "d" * 64,
                    "elf_sha256": {name: item["elf_sha256"]
                                   for name, item in manifest["variants"].items()}},
                "platform_sha256": platform_sha, "worker_id": worker,
                "platform_path": "/private/platform.json",
                "expected_bootbinary_sha256": "c" * 64,
                "overlay_sha256": {"root/saturn-generic-c/rvv-probe": probe_sha},
                "workload_sha256": "1" * 64, "runtime_sha256": "2" * 64,
                "hwdb_sha256": "3" * 64, "adapter_sha256": "4" * 64}
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            plan_path = root / "plan.json"
            plan_path.write_text(json.dumps(plan, indent=2) + "\n")
            on_disk_plan = adapter._strict_json(plan_path)
            self.assertNotIn("stage_path", on_disk_plan)
            image = {"image_id": plan["image_id"], "plan_sha256": adapter.sha256(plan_path),
                     "bootbinary_sha256": plan["expected_bootbinary_sha256"],
                     "workload_sha256": plan["workload_sha256"],
                     "runtime_sha256": plan["runtime_sha256"],
                     "overlay_sha256": plan["overlay_sha256"]}
            checked_at = 1000.0
            worker_status = {"idle": True, "instance_id": worker, "agfi": adapter.AGFI,
                             "driver_sha256": adapter.DRIVER_SHA}
            preflight = {"read_only": True, "reservation_held_after_check": False,
                         "platform_sha256": platform_sha, "checked_at": checked_at,
                         "worker": worker_status}
            postflight = {"read_only": True, "reservation_held_after_check": False,
                          "platform_sha256": platform_sha, "worker": worker_status}
            completion = {"backend": "fpga", "task": "runworkload", "returncode": 0,
                          "image_id": plan["image_id"], "worker_id": worker,
                          "worker_lease_held": True, "agfi": adapter.AGFI,
                          "driver_sha256": adapter.DRIVER_SHA, "vlen_bits": 256,
                          "started_at": 1010.0, "finished_at": 1020.0}
            guest = root / "guest"
            (guest / "variants").mkdir(parents=True)
            (guest / "identity.json").write_text(json.dumps(identity))
            (guest / "job.status").write_text("0\n")
            (guest / "collection.status").write_text("0\n")
            for name, variant in manifest["variants"].items():
                (guest / "variants" / (name + ".status")).write_text("0\n")
                (guest / "variants" / (name + ".elf.sha256")).write_text(variant["elf_sha256"] + "  program\n")
                (guest / "variants" / (name + ".stdout")).write_text(self.valid_stride_stdout())
            (guest / "probe.sha256").write_text(probe_sha + "  /root/rvv-probe\n")
            (guest / "probe.txt").write_text("RVV_GATE_PASS\nRVV_GATE_VLEN_BITS=256\nRVV_GATE_FULL=0 RVV_GATE_TAIL=0\nRVV_GATE_CYCLE_BEFORE=10\nRVV_GATE_CYCLE_AFTER=20\n")
            (guest / "cpuinfo.txt").write_text("processor : 0\nisa : rv64imafdcv\n")
            (guest / "uname.txt").write_text("Linux test\n")
            marker_lines = [
                f"SATURN_GENERIC_C_BEGIN|workload={identity['workload_id']}"
                f"|sample={identity['sample']}|nonce={identity['nonce']}",
                "SATURN_GENERIC_C_PROBE_PASS|sha=" + probe_sha,
            ]
            for name, variant in manifest["variants"].items():
                marker_lines.extend([
                    f"SATURN_ROLE_BEGIN|{name}|elf={variant['elf_sha256']}",
                    f"SATURN_ROLE_END|{name}|status=0",
                ])
            marker_lines.append("SATURN_GENERIC_C_COLLECTION=0")
            uart = ("\n".join(marker_lines)
                    + "\n*** PASSED *** after 123 cycles\nreboot: Power down\n")
            result = adapter.validate_execution(on_disk_plan, image, completion, preflight,
                                                postflight, uart, guest)
            self.assertEqual(result["status"], "correct-clean-shutdown")
            self.assertEqual(result["workload_id"], "memory-stride176-cycle-v1")
            self.assertTrue(result["guest_progress"]["runner_entered"])
            self.assertEqual(len(result["guest_progress"]["roles"]),
                             len(manifest["variants"]))
            self.assertFalse(result["hardware_cycle_semantics_verified"])

            bad_image = dict(image, plan_sha256="0" * 64)
            with self.assertRaisesRegex(ValueError, "image receipt"):
                adapter.validate_execution(on_disk_plan, bad_image, completion, preflight,
                                           postflight, uart, guest)

            bad_postflight = dict(postflight, worker=dict(worker_status, agfi="wrong"))
            with self.assertRaisesRegex(ValueError, "postflight"):
                adapter.validate_execution(on_disk_plan, image, completion, preflight,
                                           bad_postflight, uart, guest)

            (guest / "probe.sha256").write_text("not-a-digest\n")
            with self.assertRaisesRegex(ValueError, "malformed RVV probe hash"):
                adapter.validate_execution(on_disk_plan, image, completion, preflight,
                                           postflight, uart, guest)


if __name__ == "__main__":
    unittest.main()
