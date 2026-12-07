# Continuous-loop host monitoring

The optional `watchdog` module supports a deterministic host monitor. It does
not create a scheduled LLM session or send scheduled messages into a chat.

Run it from the same guarded environment as the controller, using a private
JSON config containing `root`, `initial_run`, `python`, `environment`,
`tmux_session` and optional `audit_seconds` (default1800). Invoke once per minute
with an existing user scheduler; `--audit` forces a full audit. Keep actual site
configuration and monitoring outputs outside the repository. Do not replace
other cron entries or change machine-wide services.

Each minute it checks exact owned supervisor/controller processes. Owned
reference and diagnostic children are preserved even when their output
directories are outside the watched root.
Every30
minutes it also checks both remote driver processes through strict SSH and asks
the AWS CLI to verify the intended IAM identity. It records current trial times
and worker stages without copying generated rationales, benchmark outputs or
credentials. An expired identity raises an alert; it is never worked around.

An absent supervisor qualifies for recovery only after the previous controller
has completed, no controller remains, both drivers are verified idle, and AWS
identity matches. Existing finality/review and dispatch checks must pass. The
normal supervisor repeats full hardware/network/correctness checks on launch.
The watchdog preserves the old state and starts the supervisor in a new window
of the owner's tmux. It permits at most one restart per completed result and
supervisor source revision. Repeated failure requires investigation.

Incomplete/failed benchmarks are never blindly retried. Active drivers are never
signaled. Existing root/external STOP controls, an intentional stopped state and
`root/monitor/STOP` prevent recovery. The last file disables monitoring activity
without stopping the experiment; remove the scheduler entry as well to uninstall.
Create that monitor STOP file before a manual coordinator handoff and remove it
after the replacement is healthy, so recovery does not race the planned change.

A supervisor configured with `review_after_family` ends a completed bounded
tranche in `awaiting-tranche-review`, after any due held-out validation. The
watchdog reports `review-required` and does not restart it. Active controllers
and drivers still take priority and are preserved during a review handoff.

Private outputs are `monitor/status.json`, `monitor/audits.jsonl`, optional
`monitor/attention.json`, preserved state snapshots and a recovery ledger.
Attention is also displayed in the owner's tmux; this does not guarantee an
off-host notification. Audit records are separate from benchmark measurements
and do not establish successful execution or a new independent timing sample.

Monitoring reduces unattended downtime. Browser authentication, failed
correctness/hardware gates, host outages and normal preparation/round barriers
can still leave hardware idle; a30-minute audit is not a zero-downtime guarantee.

An explicitly launched replacement coordinator clears historical process stop
and error fields; current root/external STOP files still prevent dispatch. This
keeps a completed handoff's old stop flag from disabling future monitor recovery.
The planner supplies compact previously tested knobs alongside untested bounded
examples. After three invalid proposals it can choose deterministic novel
contrasts in that same validated domain, recording `planner-fallback.json` and
marking them as not model-generated. Frozen fields and all workload/security
checks remain mandatory; an exhausted domain still requires a different family.

## Sparse workload transfers

Large guest images can contain mostly zero-filled space. Copying them without
sparse-file handling allocates those zeroes on the host. The pinned FireSim
manager also recopies accumulated transfer inputs into the slot; this can undo
post-run compaction of older images. The local adapter now preserves sparse
allocation in rsync, put/get and the pinned slot-copy command. Logical image
contents and simulation settings stay unchanged. Integration tests compare
content hashes and physical allocation using real copies.

If storage maintenance is required, preserve failure logs and input archives,
verify drivers are idle, restrict operations to owned regular files, and verify
logical hashes before/after compaction. Do not prune live Ray objects or other
users' Docker resources. Setup failures carry no UART result from an earlier
workload; failed runworkload steps retain UART only when its timestamp is fresh.

Sparse tar archives can still contain allocated zero-filled extents. FireSim
staging now removes those extents from each newly unpacked private rootfs before
the image is retained and transferred. Staging also requires at least 2 GiB of
free space before unpacking, so low space fails before starting a driver.
Recovery compacts existing container input copies only while drivers are idle,
with matching hashes before and after. It preserves the images and run evidence.

The supervisor also checks Claude CLI sign-in status before dispatching a new
Claude-planned campaign. An expired planner session leaves it waiting at
preflight for owner sign-in. This check reads status metadata and does not read
credentials; actual model requests still authenticate normally. A session that
expires during an existing campaign can still require an inspected recovery
after its active tasks drain.
