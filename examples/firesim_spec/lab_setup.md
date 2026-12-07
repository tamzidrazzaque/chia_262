# Shared-host SPEC cluster setup

This guide covers the reusable setup extracted from the lab bring-up notes.
Private deployment addresses, credentials and historical run logs stay outside
this repository. Current measured results are in
[the research handoff](../boom_cost_model/research/HANDOFF.md).

## Prepare a workspace and an existing FPGA

Use an owned writable SPEC installation: compilation modifies its build, run
and executable directories. Activate the pinned Chia Python/Ray environment and
verify Docker access on the compiler host and the existing F2. Keep the selected
compiler, container images and FireMarshal revision pinned. The helper checks
Python 3.10.19 and Ray 2.54.0.

Set these example paths and the existing F2 address for your deployment:

```bash
export CHIA_WORKSPACE=/path/to/workspace
export SPEC_DIR=/path/to/owned/spec2017
export F2_IP=203.0.113.10
export F2_KEY="$HOME/.ssh/chia_research_aws.pem"
cd "$CHIA_WORKSPACE/chia"

python examples/firesim_spec/prepare_cluster.py \
  --spec-year 2017 --spec-dir "$SPEC_DIR" \
  --f2-ip "$F2_IP" --ssh-key "$F2_KEY" \
  --output "$CHIA_WORKSPACE/run"

python examples/firesim_spec/stage_existing_f2.py \
  --f2-ip "$F2_IP" --ssh-key "$F2_KEY" \
  --output "$CHIA_WORKSPACE/run"
```

The address above is a documentation placeholder. Preparation generates
`cluster.yaml`, `env.sh`, image identities and runtime files. It creates a
private Ray token without printing it. Staging transfers the pinned FireSim
image and token over SSH and checks the host SDK revision. Supply
`--images-json` to preparation for imported image identities, or
`--image-archive` to staging for an offline Docker archive. Staging records the
actual imported runtime image identity in the generated configuration.

For an F2 without Docker, `install_docker_offline.sh` installs an official static
archive transferred separately to the host. It configures a local Unix socket
and refuses to replace an existing daemon. Keep archive provenance and hashes
with the private deployment records.

## Start and validate the cluster

The generated configuration mounts the source checkout read-only at
`/opt/chia-research`, uses authenticated Ray and strict SSH host checks, and
loads the process-level loopback guard. Existing SSH forwarding policy must
match the selected tunnel arrangement. Where an owned loopback relay is used,
pass its readiness file through `--ssh-loopback-relay-ready` during preparation.
See the [cluster configuration reference](../../docs/user_guides/cluster_config_reference.rst).

After reviewing the generated configuration and checking assigned resources:

```bash
source "$CHIA_WORKSPACE/run/env.sh"
chia up --yes "$CHIA_WORKSPACE/run/cluster.yaml"
```

Use `--add` when adding the FPGA worker to an already running cluster. The
existing-F2 path retains the instance after evaluation, including on failure.
Verify the image, shell, matching driver and source revisions before measuring.
The registered targets and measurement contract are described in
[MULTI_ARCHITECTURE.md](../boom_cost_model/MULTI_ARCHITECTURE.md).

Run QEMU functional checks and the installed native SPEC comparisons before
hardware timing. QEMU time is not a hardware performance label. Keep the
baseline flags and native comparison tolerances unchanged. XZ's complete
canonical input sequence requires the whole-benchmark mode described in
[SPEC_EXPANSION.md](../boom_cost_model/SPEC_EXPANSION.md).

Store generated configurations, tokens, licensed material, images and raw logs
outside version control. Public numerical exports retain measurement identity
hashes and explicitly label reused observations. Full-suite qualification and
performance coverage remain separate from this setup procedure.
