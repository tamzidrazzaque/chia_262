"""Bounded feedback proposer for the Saturn cost-model search.

This process never builds or dispatches hardware work.  It watches the private
controller state and adds at most one new proposal per completed, measured
candidate when the pending queue is below a configured bound.  The proposal
policy uses CHIA's existing Codex backend with sanitized measured history.
Only validated, previously untested cost profiles can enter the queue.
"""

from __future__ import annotations

import argparse
import fcntl
import json
import os
from pathlib import Path
import time
import tempfile
import hashlib
import re

from examples.rocket_cost_model.vector_cost_model import BASE_COSTS, proposal as validate_proposal

_UNSAFE_SECRET_VALUE = re.compile(
    r'\b(?:api[_ -]?key|access[_ -]?token|refresh[_ -]?token|password|passwd|'
    r'authorization|bearer)\b\s*[:=]\s*\S+|\bbearer\s+\S+|'
    r'-----BEGIN [A-Z ]*PRIVATE KEY-----|'
    r'\b(?:sk-[A-Za-z0-9_-]{16,}|gh[pousr]_[A-Za-z0-9]{20,}|'
    r'github_pat_[A-Za-z0-9_]{20,}|AKIA[0-9A-Z]{16})\b', re.I)
from examples.rocket_cost_model.saturn_spec.staging import CYCLE_PROTOCOL


def read(path: Path) -> dict:
    value = json.loads(path.read_text())
    if not isinstance(value, dict):
        raise ValueError(f"expected JSON object: {path}")
    return value


def existing(queue: Path) -> tuple[set[str], set[str]]:
    ids, signatures = set(), set()
    for path in queue.glob("*.json"):
        try:
            proposal = read(path)
            validate_proposal({'changes': proposal['changes'], 'rationale': 'Existing profile'})
            ids.add(str(proposal["candidate_id"]))
            signatures.add(profile_signature(proposal['changes']))
        except (OSError, KeyError, TypeError, ValueError):
            continue
    return ids, signatures


def profile_signature(changes: dict) -> str:
    """Compare effective costs, including defaults omitted from sparse edits."""
    return json.dumps({**BASE_COSTS, **changes}, sort_keys=True)


def next_id(ids: set[str]) -> str:
    numbers = [int(value.split(".", 1)[1]) for value in ids
               if value.startswith("3.") and value.split(".", 1)[1].isdigit()]
    return f"3.{max(numbers, default=1) + 1}"


def _safe_evidence(value, depth=0):
    """Copy bounded structured diagnostics without paths, logs, or raw outputs."""
    if depth > 4:
        raise ValueError('feedback evidence is nested too deeply')
    if value is None or type(value) in (bool, int, float):
        return value
    if isinstance(value, str):
        if len(value) > 500 or '\n' in value or '\r' in value or '/' in value or '\\' in value \
                or _UNSAFE_SECRET_VALUE.search(value):
            raise ValueError('feedback evidence contains an unsafe or oversized string')
        return value
    if isinstance(value, list) and len(value) <= 64:
        return [_safe_evidence(item, depth + 1) for item in value]
    if isinstance(value, dict) and len(value) <= 64:
        result = {}
        for key, item in value.items():
            if key == 'reference_output_sha256':
                if not isinstance(item, str) or not re.fullmatch(r'[0-9a-f]{64}', item):
                    raise ValueError('reference output evidence must be a SHA-256 digest')
                result[key] = item
                continue
            if not isinstance(key, str) or len(key) > 80 or re.search(
                    r'path|file|log|stdout|stderr|output|credential|secret|license|'
                    r'(?:^|[_-])(?:key|token|password|passwd|auth|authorization|bearer|pem|cookie|session)(?:$|[_-])|'
                    r'(?:api|access|refresh|auth)token|apiKey|privateKey|sessionId|sessionToken|'
                    r'cookieValue|authHeader',
                    key, re.I):
                raise ValueError('feedback evidence contains a disallowed field')
            result[key] = _safe_evidence(item, depth + 1)
        return result
    raise ValueError('feedback evidence must be bounded JSON data')


def _safe_reasoning(value):
    if not isinstance(value, str) or len(value) > 2000 or '\n' in value or '\r' in value \
            or re.search(r'(?:^|\s)/(?:home|scratch|tmp|mnt|nscratch)/|[A-Za-z]:\\', value):
        raise ValueError('proposal reasoning is not a bounded path-free summary')
    return value


def sanitize_workload_context(value: dict) -> dict:
    """Validate compact configuration context before passing it to a proposal model."""
    if not isinstance(value, dict):
        raise ValueError('workload context must be a JSON object')
    return _safe_evidence(value)


def validate_feedback_proposal(value: dict, allowed_evidence_ids=None) -> dict:
    """Require a causal explanation linking prior evidence to the next probe."""
    if not isinstance(value, dict) or set(value) != {
            'changes', 'rationale', 'evidence_reasoning', 'evidence_used'}:
        raise ValueError('proposal must contain changes, rationale, evidence_reasoning, and evidence_used')
    selected = validate_proposal({'changes': value['changes'], 'rationale': value['rationale']})
    reasoning = value['evidence_reasoning']
    if not isinstance(reasoning, str) or not reasoning.strip():
        raise ValueError('evidence_reasoning must explain the next coefficient sensitivity')
    cited = value['evidence_used']
    allowed = set(allowed_evidence_ids or ())
    if not isinstance(cited, list) or not cited or any(
            not isinstance(item, str) or item not in allowed for item in cited):
        raise ValueError('evidence_used must cite one or more measured candidate IDs in the supplied history')
    if not any(candidate_id in reasoning for candidate_id in cited):
        raise ValueError('evidence_reasoning must name a cited measured candidate ID')
    _safe_reasoning(selected['rationale'])
    _safe_reasoning(reasoning)
    return {**selected, 'evidence_reasoning': reasoning, 'evidence_used': cited}


def _append_diagnostics(entry, item):
    evidence = item.get('compiler_evidence')
    if isinstance(evidence, dict):
        item = {**evidence, **item}
    for key in ('cost_trace', 'profitability_boundary', 'profile', 'correctness', 'review_feedback'):
        if key in item:
            entry[key] = _safe_evidence(item[key])
    target_input = item.get('target_input_identity')
    target = dict(target_input) if isinstance(target_input, dict) else {}
    codegen = item.get('codegen')
    if isinstance(codegen, dict):
        digest = codegen.get('sha256')
        summary = codegen.get('summary')
        if isinstance(digest, str) and re.fullmatch(r'[0-9a-f]{64}', digest) \
                and isinstance(summary, str) and len(summary) <= 500 \
                and '\n' not in summary and '/' not in summary and '\\' not in summary:
            entry['codegen'] = {'sha256': digest, 'summary': summary}
    identity = item.get('identity', {})
    if isinstance(identity, dict):
        target.update({key: identity[key] for key in ('agfi', 'platform_sha256', 'driver_sha256',
                    'vlen_bits', 'input_id', 'role') if key in identity})
    if target:
        entry['target_input_identity'] = _safe_evidence(target)


def measured_history(state: dict) -> list[dict]:
    """Forward only validated workload cycles and sanitized proposal evidence."""
    history = []
    for item in state.get('candidates', []):
        cycles = item.get('workload_invocation_cycles')
        if item.get('status') != 'complete' or type(cycles) is not int or cycles <= 0:
            continue
        changes = item.get('proposal', {}).get('changes')
        if not isinstance(changes, dict):
            continue
        validated = validate_proposal({'changes': changes, 'rationale': 'Measured history'})
        entry = {'candidate_id': item.get('candidate_id'), 'changes': validated['changes'],
                 'workload_invocation_cycles': cycles}
        proposal_record = item.get('proposal', {})
        for field in ('rationale', 'evidence_reasoning'):
            value = proposal_record.get(field)
            if isinstance(value, str) and value.strip():
                entry[field] = _safe_reasoning(value)
        for key in ('baseline_workload_invocation_cycles', 'whole_boot_simulation_cycles',
                    'baseline_whole_boot_simulation_cycles'):
            value = item.get(key)
            if type(value) is int and value > 0:
                entry[key] = value
        _append_diagnostics(entry, item)
        required = ('cost_trace', 'profitability_boundary', 'codegen', 'correctness',
                    'review_feedback', 'target_input_identity')
        entry['missing_evidence'] = [field for field in required if field not in entry]
        history.append(entry)
    return history


def paired_feedback_state(root: Path, profiles: Path) -> dict:
    """Translate hash-verified fresh pairs into the proposal history schema.

    Cost edits must come from recorded proposals, never inferred from an ELF.
    The result contains numeric comparisons only, without licensed outputs.
    """
    progress = read(root / 'progress.json')
    by_bundle = {}
    for item in progress['history']:
        if item.get('status') != 'measured':
            continue
        recorded = item['proposal']
        selected = recorded if 'changes' in recorded else read(profiles / (recorded['candidate_id'] + '.json'))
        validate_proposal({key: selected[key] for key in ('changes', 'rationale')})
        by_bundle[item['candidate']['bundle_sha256']] = {
            'proposal': selected, 'prepared': item['candidate']}
    records = []
    samples = progress['samples']
    for offset in range(0, len(samples) - 1, 2):
        receipts = []
        for sample in samples[offset:offset + 2]:
            path = Path(sample['receipt'])
            if path.is_absolute() or '..' in path.parts:
                raise ValueError('unsafe paired receipt path')
            receipt = read(root / path)
            checksum = hashlib.sha256(json.dumps(receipt, sort_keys=True).encode()).hexdigest()
            if checksum != sample['receipt_sha256'] or receipt.get('status') != 'correct' or receipt.get('backend') != 'fpga':
                raise ValueError('paired receipt is altered or incorrect')
            invocation = receipt.get('workload_invocation_target_cycles')
            whole_boot = receipt.get('whole_boot_simulation_cycles')
            if type(invocation) is not int or invocation <= 0:
                raise ValueError('paired receipt lacks workload_invocation_target_cycles; legacy receipts are rejected')
            if type(whole_boot) is not int or whole_boot <= 0:
                raise ValueError('paired receipt lacks whole_boot_simulation_cycles context')
            wrapper_sha = receipt.get('identity', {}).get('cycle_wrapper_sha256')
            if receipt.get('identity', {}).get('protocol') != CYCLE_PROTOCOL or \
                    not isinstance(wrapper_sha, str) or not re.fullmatch(r'[0-9a-f]{64}', wrapper_sha) or \
                    receipt.get('cycle_wrapper_sha256') != wrapper_sha or \
                    receipt.get('target_cycle_counter') != 'rdcycle':
                raise ValueError('paired receipt lacks validated cycle-wrapper protocol identity')
            if invocation != sample['workload_invocation_cycles'] or \
                    whole_boot != sample['whole_boot_simulation_cycles']:
                raise ValueError('paired sample cycles differ from receipt')
            receipts.append(receipt)
        roles = {r['identity']['role']: r for r in receipts}
        if set(roles) != {'2-generic-vector', '3-saturn-aware'}:
            raise ValueError('incomplete baseline/candidate pair')
        baseline, candidate = roles['2-generic-vector'], roles['3-saturn-aware']
        for field in ('worker_id', 'platform_sha256', 'input_id', 'phase'):
            if baseline['identity'].get(field) != candidate['identity'].get(field):
                raise ValueError('paired receipt controls differ')
        if baseline['identity'].get('cycle_wrapper_sha256') != candidate['identity'].get('cycle_wrapper_sha256'):
            raise ValueError('paired roles used different cycle wrappers')
        if candidate['identity']['phase'] == 'holdout':
            continue  # reference results never feed the proposal agent
        prepared = by_bundle.get(candidate['identity']['bundle_sha256'])
        if prepared is None:
            continue
        selected = prepared['proposal']
        proposal_record = {key: selected[key] for key in ('changes', 'rationale')}
        if selected.get('evidence_reasoning'):
            proposal_record['evidence_reasoning'] = selected['evidence_reasoning']
        if selected.get('evidence_used'):
            proposal_record['evidence_used'] = selected['evidence_used']
        if selected.get('evidence_used'):
            proposal_record['evidence_used'] = selected['evidence_used']
        record = {'candidate_id': selected['candidate_id'], 'status': 'complete',
            'proposal': proposal_record,
            'workload_invocation_cycles': candidate['workload_invocation_target_cycles'],
            'baseline_workload_invocation_cycles': baseline['workload_invocation_target_cycles'],
            'whole_boot_simulation_cycles': candidate['whole_boot_simulation_cycles'],
            'baseline_whole_boot_simulation_cycles': baseline['whole_boot_simulation_cycles'],
            'correctness': {'status': candidate['status'], 'backend': candidate['backend']},
            'identity': {key: candidate['identity'][key] for key in
                ('agfi', 'platform_sha256', 'driver_sha256', 'vlen_bits', 'input_id', 'role')
                if key in candidate['identity']}}
        _append_diagnostics(record, prepared['prepared'])
        records.append(record)
    return {'baseline': {
        'workload_invocation_cycles': records[-1]['baseline_workload_invocation_cycles'] if records else None,
        'whole_boot_simulation_cycles': records[-1]['baseline_whole_boot_simulation_cycles'] if records else None},
        'candidates': records}


def codex_proposal(payload: dict, model: str | None = None) -> dict:
    """Call the existing CHIA CLI backend; imports remain lazy for offline tests."""
    from chia.models.codex import CodexLLM
    settings = read(Path(__file__).with_name('saturn_proposer_model.json'))
    selected_model = model or settings['model']
    effort = settings['reasoning_effort']
    print(f'Saturn proposal model={selected_model} reasoning={effort}', flush=True)
    with tempfile.TemporaryDirectory(prefix='saturn-proposal-') as scratch:
        llm = CodexLLM(model=selected_model, reasoning_effort=effort,
            work_dir=scratch, sandbox='read-only',
            dangerously_bypass_approvals_and_sandbox=False, approval_policy='never',
            extra_cli_args=['--disable', 'shell_tool', '--disable', 'unified_exec'],
            resume_session=False, ephemeral=True, retries=1,
            system_message='Propose GCC vector costs using only the supplied numeric evidence. '
                'Do not use tools, read files, run commands, or access network services. '
                'Return JSON with changes, rationale, evidence_reasoning, and evidence_used. '
                'evidence_used must list candidate IDs present in measured_history. In evidence_reasoning, '
                'name at least one cited candidate ID and prior measurements or diagnostics and explain why they select the next coefficient '
                'sensitivity and expected profitability/codegen response. Do not claim evidence missing '
                'from the payload. Keep ISA, flags and workloads fixed.')
        result = llm.prompt(json.dumps(payload), tools=[])
        if not result.success:
            raise RuntimeError('CHIA Codex proposal failed')
        history = payload.get('measured_history', [])
        evidence_ids = {item.get('candidate_id') for item in history
                        if isinstance(item, dict) and isinstance(item.get('candidate_id'), str)}
        return validate_feedback_proposal(json.loads(result.result), evidence_ids)


def publish_json(path: Path, value: dict) -> None:
    """Durably publish a JSON record while the queue-local lock is held."""
    temporary = path.with_name('.' + path.name + '.pending')
    with temporary.open('w') as stream:
        stream.write(json.dumps(value, indent=2) + '\n')
        stream.flush()
        os.fsync(stream.fileno())
    temporary.replace(path)
    directory = os.open(str(path.parent), os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)


def propose(queue: Path, state: dict, memory: dict, max_pending: int,
            generate=codex_proposal, model: str | None = None, budget: int = 12) -> bool:
    """Serialize proposers and reserve each measured source before publication.

    A durable reservation consumes budget even if a crash prevents publication.
    Recovery skips that source; an operator can inspect the saved reservation
    rather than risk publishing a second proposal for the same measurement.
    """
    queue.mkdir(mode=0o700, parents=True, exist_ok=True)
    with (queue / '.feedback.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        return _propose_locked(queue, state, memory, max_pending, generate, model, budget)


def _propose_locked(queue: Path, state: dict, memory: dict, max_pending: int,
                    generate, model: str | None, budget: int) -> bool:
    if not 1 <= max_pending <= 16 or not 1 <= budget <= 100:
        raise ValueError('invalid proposal queue bound or total budget')
    journal_path = queue / '.feedback-journal.state'
    journal = read(journal_path) if journal_path.exists() else {'reservations': []}
    reservations = journal['reservations']
    used_ids = set(memory.get('generated', [])) | {item['candidate_id'] for item in reservations}
    if len(used_ids) >= budget:
        return False
    ids, signatures = existing(queue)
    records = state.get('candidates', [])
    done = {item.get('candidate_id') for item in records}
    terminal = {item.get('candidate_id') for item in records
                if item.get('status') in ('complete', 'rejected')}
    active = {item.get('candidate_id') for item in records
              if item.get('status') not in ('complete', 'rejected')}
    pending = len((ids - terminal) | active)
    signatures.update(profile_signature(item['proposal']['changes']) for item in reservations)
    if pending >= max_pending:
        return False
    handled = set(memory.get("feedback_proposals", [])) | {item['source_id'] for item in reservations}
    completed = [item for item in state.get("candidates", [])
                 if item.get("status") == "complete"
                 and type(item.get("workload_invocation_cycles")) is int
                 and item['workload_invocation_cycles'] > 0
                 and isinstance(item.get('proposal', {}).get('changes'), dict)
                 and item.get("candidate_id") not in handled]
    if not completed:
        return False
    source = completed[-1]
    payload = {
        'goal': 'Reduce measured MCF cycles on the fixed Saturn RVV target',
        'cost_bounds': [1, 64], 'allowed_fields': sorted(BASE_COSTS),
        'baseline_workload_invocation_cycles': state.get('baseline', {}).get('workload_invocation_cycles'),
        'baseline_whole_boot_simulation_cycles': state.get('baseline', {}).get('whole_boot_simulation_cycles'),
        'measured_history': measured_history(state),
        'already_proposed': [json.loads(value) for value in sorted(signatures)],
        'instructions': 'Use measured outcomes to propose one untested profile. Include evidence_used with '
                        'one or more candidate IDs from measured_history. Include evidence_reasoning that '
                        'names a cited ID plus previous measurements/diagnostics and explains why they select the next '
                        'coefficient sensitivity. Explain expected codegen and falsification. Do not infer missing evidence.'
    }
    evidence_ids = {item.get('candidate_id') for item in payload['measured_history']
                    if isinstance(item, dict) and isinstance(item.get('candidate_id'), str)}
    selected = validate_feedback_proposal(generate(payload, model), evidence_ids)
    signature = profile_signature(selected['changes'])
    if signature in signatures:
        raise ValueError('model repeated an existing cost profile')
    candidate_id = next_id(ids | used_ids | {value for value in done if isinstance(value, str)})
    output = {'candidate_id': candidate_id, **selected}
    reservations.append({'source_id': source['candidate_id'],
                         'receipt_sha256': source.get('receipt_sha256'),
                         'candidate_id': candidate_id, 'proposal': output})
    # This is the authoritative source/budget ledger, independent of --memory.
    # Reserve first so a crash after publishing cannot duplicate this source.
    publish_json(journal_path, journal)
    publish_json(queue / f'{candidate_id}.json', output)
    memory.setdefault("feedback_proposals", []).append(source["candidate_id"])
    memory.setdefault('generated', []).append(candidate_id)
    return True


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--queue", type=Path, required=True)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--state", type=Path)
    source.add_argument('--paired-campaign', type=Path,
                        help='verified paired progress/receipt directory instead of legacy state')
    parser.add_argument('--profiles-dir', type=Path,
                        help='recorded cost proposals (defaults to queue) for paired history')
    parser.add_argument("--memory", type=Path, required=True,
                        help="private proposer state; never share the controller state file")
    parser.add_argument("--poll-seconds", type=float, default=30.0)
    parser.add_argument("--max-pending", type=int, default=4)
    parser.add_argument("--watch", action="store_true")
    parser.add_argument('--model', help='Optional CHIA Codex model override')
    parser.add_argument('--budget', type=int, default=12)
    args = parser.parse_args()
    while True:
        state = (paired_feedback_state(args.paired_campaign, args.profiles_dir or args.queue)
                 if args.paired_campaign else read(args.state))
        memory = read(args.memory) if args.memory.exists() else {"feedback_proposals": []}
        propose(args.queue, state, memory, args.max_pending, model=args.model, budget=args.budget)
        args.memory.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        args.memory.write_text(json.dumps(memory, indent=2) + "\n")
        if not args.watch:
            return
        time.sleep(args.poll_seconds)


if __name__ == "__main__":
    main()
