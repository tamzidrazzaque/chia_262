"""Optional policies for running a baseline on a shared, SSH-only lab host."""

import re


def validate_fpga_status(status: str, agfi: str, shell: str | None = None,
                         allow_cleared: bool = False) -> dict:
    """Verify slot zero; accept normal cleanup only after separate run evidence.

    Before execution the exact requested image must be loaded. After successful
    execution FireSim may have cleared it. A different loaded image, bad shell,
    tool error or ambiguous/missing slot row always fails.
    """
    rows = re.findall(r'^AFI\s+0\s+(agfi-[0-9a-f]+|No AFI)\s+(\w+)\s+(\d+)\s+'
                      r'(\S+)\s+(\d+)\s+(0x[0-9a-fA-F]+)\s*$', status, re.MULTILINE)
    if len(rows) != 1:
        raise ValueError('missing or ambiguous FPGA slot-zero status')
    image, state, code, error, error_code, actual_shell = rows[0]
    if error != 'ok' or int(error_code) != 0 or (shell is not None and actual_shell != shell):
        raise ValueError('FPGA shell or tool error differs from the measured target')
    loaded = state == 'loaded' and int(code) == 0 and image == agfi
    cleared = allow_cleared and state == 'cleared' and int(code) == 1 and image == 'No AFI'
    if not (loaded or cleared):
        raise ValueError('FPGA image state differs from the measured target')
    return {'AGFI': image, 'state': state, 'shell': actual_shell}


def disable_optional_ec2_debug_servers(deploy_module) -> None:
    """Keep FireSim's optional debug hooks from starting or killing host services.

    Args:
        deploy_module: The pinned FireSim run_farm_deploy_managers module.

    This affects only this manager process. FPGA programming, simulation, and
    assertions remain enabled; batch workloads do not require interactive JTAG.
    """
    manager = getattr(deploy_module, "EC2InstanceDeployManager", None)
    if manager is None or not all(callable(getattr(manager, method, None))
                                  for method in ("start_ila_server", "kill_ila_server")):
        raise RuntimeError("FireSim debug hooks changed; review the pinned runtime before startup")

    def skip_debug(self):
        self.instance_logger("Lab baseline: optional JTAG/debug service startup and cleanup skipped")

    manager.start_ila_server = skip_debug
    manager.kill_ila_server = skip_debug


def use_prepared_ec2_sdk(deploy_module, revision: str, run) -> None:
    """Verify staged SDK and refuse conflicting modules without changing services.

    Args:
        deploy_module: The pinned FireSim run_farm_deploy_managers module.
        revision: Exact Git commit of the SDK already installed on the host.
        run: Host command runner that raises when a command fails.

    This process-local policy replaces automatic SDK downloads and XRT package
    removal on an offline-prepared host. FPGA loading remains
    enabled. A conflicting module is an explicit failure, never auto-unloaded.
    """
    if not re.fullmatch(r"[0-9a-f]{40}", revision):
        raise ValueError("Expected an exact staged SDK Git revision")
    manager = getattr(deploy_module, "EC2InstanceDeployManager", None)
    if manager is None or not all(callable(getattr(manager, name, None)) for name in
            ("get_and_install_aws_fpga_sdk", "unload_xrt_and_xocl",
             "copy_sim_slot_infrastructure")):
        raise RuntimeError("FireSim SDK hooks changed; review the pinned runtime before startup")

    active_guard = ("if pgrep -x FireSim-f2 >/dev/null; then "
                    "echo 'Active FPGA simulation; refusing to clear or load the slot' >&2; "
                    "exit 1; fi; ")
    copy_slot = manager.copy_sim_slot_infrastructure

    def copy_idle_slot(self, *args, **kwargs):
        # Infrastructure copying precedes clear/flash and can replace live files.
        # Refuse before copying, as well as immediately before programming.
        run(active_guard)
        return copy_slot(self, *args, **kwargs)

    def verify_sdk(self):
        actual = str(run("git -C /home/ubuntu/aws-fpga rev-parse HEAD")).strip()
        if actual != revision:
            raise RuntimeError("Staged FPGA SDK does not match the configured revision")
        run("command -v fpga-load-local-image >/dev/null && command -v fpga-describe-local-image >/dev/null")
        self.instance_logger("Lab baseline: verified staged SDK; no download or installation")

    def verify_no_conflict(self):
        run(active_guard + "for module in xocl xclmgmt; do test ! -d /sys/module/$module || "
            "{ echo 'Conflicting FPGA module loaded; services were not changed' >&2; exit 1; }; done")
        self.instance_logger("Lab baseline: no conflicting FPGA modules; services unchanged")

    manager.get_and_install_aws_fpga_sdk = verify_sdk
    manager.unload_xrt_and_xocl = verify_no_conflict
    manager.copy_sim_slot_infrastructure = copy_idle_slot
