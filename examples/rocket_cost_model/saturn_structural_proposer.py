"""Generate one evidence-bound structural Saturn proposal, without execution.

This lane is intentionally separate from ``saturn_feedback_proposer``. It
reads a reviewed structural record, asks CHIA's tool-free Codex backend for one
falsifiable proposal, validates that proposal against the checked-in schema,
and writes it to a private directory. It never builds, queues, or dispatches
compiler or hardware work.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import tempfile
from typing import Any
import uuid

from examples.rocket_cost_model.saturn_structural_proposal import (
    load_record,
    validate_record,
)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def load_v3_seed(path: Path) -> tuple[dict, dict, dict]:
    """Load the checked-in V3 proposal and verify its local evidence bindings."""
    path = path.resolve()
    record = load_record(path)
    if record.get('proposal_id') != 'saturn-indexed-memory-v3':
        raise ValueError('structural proposer currently requires the reviewed V3 seed')
    validation_dir = path.parent
    patch_path = validation_dir / 'indexed-memory-v3.patch'
    local_path = validation_dir / 'local-validation.json'
    if not patch_path.is_file() or not local_path.is_file():
        raise ValueError('V3 patch or local validation record is missing')
    patch_hash = _sha256(patch_path)
    if record['intervention'].get('patch_sha256') != patch_hash:
        raise ValueError('V3 proposal patch hash does not match the checked-in patch')
    local_hash = _sha256(local_path)
    local_evidence = [item for item in record['hypothesis']['evidence']
                      if item['locator'].endswith('/local-validation.json')]
    if not any(item.get('revision') == f'sha256:{local_hash}'
               for item in local_evidence):
        raise ValueError('V3 local validation hash does not match the proposal evidence')
    local = json.loads(local_path.read_text())
    treatment = local.get('treatments', {})
    if local.get('model_id') != 'saturn-vlen256-indexed-memory' \
            or local.get('model_version') != 3 \
            or local.get('status') != 'local_full_application_correctness_passed_hardware_not_approved' \
            or treatment.get('v3_patch_sha256') != patch_hash \
            or local.get('nab_test', {}).get('qemu_exit_code') != 0 \
            or local.get('nab_test', {}).get('specdiff_exit_code') != 0:
        raise ValueError('V3 local validation record does not bind the expected successful evidence')
    compiler_revision = (
        'V3 compiler ' + treatment.get('v3_compiler_sha256', '')
        + '; width-only compiler ' + treatment.get('width_only_compiler_sha256', '')
    )
    if not any(item.get('kind') == 'compiler-dump'
               and item.get('locator', '').endswith('/path-scope-audit.md')
               and item.get('revision') == compiler_revision
               for item in record['hypothesis']['evidence']):
        raise ValueError('V3 compiler hashes do not match the proposal evidence')
    gates = record['lifecycle']['validation']
    if any(gates[name]['status'] != 'passed' for name in ('build', 'correctness', 'codegen')):
        raise ValueError('V3 seed has not passed its local build/correctness/codegen gates')
    return record, local, {
        'proposal_record_sha256': _sha256(path),
        'local_validation_sha256': local_hash,
        'patch_sha256': patch_hash,
    }


def _validate_draft(draft: Any, evidence_count: int) -> dict:
    if not isinstance(draft, dict):
        raise ValueError('Codex output must be a JSON object')
    required = {
        'mechanism', 'claim', 'evidence_indices', 'falsification_conditions',
        'known_limits', 'intervention', 'prediction', 'rationale',
    }
    if set(draft) != required:
        raise ValueError(f'proposal draft must contain exactly {sorted(required)}')
    mechanism_values = {
        'expected-width', 'active-vl', 'fp-arithmetic', 'integer-arithmetic',
        'indexed-strided-memory', 'contiguous-memory', 'segmented-memory',
        'permutation', 'scalar-vector-transfer', 'reduction', 'other',
    }
    if not isinstance(draft['mechanism'], str) or draft['mechanism'] not in mechanism_values:
        raise ValueError('proposal has an unknown mechanism')
    if not isinstance(draft['claim'], str) or len(draft['claim']) < 20:
        raise ValueError('proposal claim must contain at least 20 characters')
    if not isinstance(draft['rationale'], str) or len(draft['rationale']) < 8:
        raise ValueError('proposal rationale must contain at least 8 characters')
    indices = draft['evidence_indices']
    if not isinstance(indices, list) or not indices:
        raise ValueError('proposal must cite at least one seed evidence index')
    if any(type(index) is not int or not 0 <= index < evidence_count for index in indices):
        raise ValueError('proposal cites an unknown seed evidence index')
    for key in ('falsification_conditions', 'known_limits'):
        value = draft[key]
        if not isinstance(value, list) or any(not isinstance(item, str) for item in value):
            raise ValueError(f'{key} must be an array of strings')
    intervention = draft['intervention']
    if not isinstance(intervention, dict) or set(intervention) != {
            'description', 'scope', 'controls'}:
        raise ValueError('intervention must provide only description, scope, and controls')
    if not isinstance(intervention['description'], str) or len(intervention['description']) < 10:
        raise ValueError('intervention description is too short')
    for key in ('scope', 'controls'):
        if not isinstance(intervention[key], list) \
                or any(not isinstance(item, str) or not item for item in intervention[key]):
            raise ValueError(f'intervention {key} must be a nonempty array of strings')
    prediction = draft['prediction']
    if not isinstance(prediction, dict) or set(prediction) != {
            'cost_records', 'vectorizer_decision', 'code_generation', 'performance_direction'}:
        raise ValueError('prediction has an unexpected shape')
    if prediction['performance_direction'] not in ('improve', 'regress', 'neutral', 'unknown'):
        raise ValueError('prediction has an invalid performance direction')
    for key in ('cost_records',):
        if not isinstance(prediction[key], list) or any(not isinstance(item, str) for item in prediction[key]):
            raise ValueError(f'prediction {key} must be an array of strings')
    for key in ('vectorizer_decision', 'code_generation'):
        if not isinstance(prediction[key], str) or not prediction[key]:
            raise ValueError(f'prediction {key} must be a nonempty string')
    return draft


def codex_structural_draft(packet: dict, model: str | None = None) -> dict:
    """Ask CHIA Codex for a bounded JSON draft with no tools or filesystem access."""
    from examples.rocket_cost_model.saturn_feedback_proposer import read

    from chia.models.codex import CodexLLM

    settings = read(Path(__file__).with_name('saturn_proposer_model.json'))
    selected_model = model or settings['model']
    with tempfile.TemporaryDirectory(prefix='saturn-structural-proposal-') as scratch:
        llm = CodexLLM(
            model=selected_model,
            reasoning_effort=settings['reasoning_effort'],
            work_dir=scratch,
            sandbox='read-only',
            dangerously_bypass_approvals_and_sandbox=False,
            approval_policy='never',
            extra_cli_args=['--disable', 'shell_tool', '--disable', 'unified_exec'],
            resume_session=False,
            ephemeral=True,
            retries=1,
            system_message=(
                'Propose one falsifiable structural GCC cost-model hypothesis using only the '
                'supplied sanitized evidence. Do not use tools, read files, run commands, or '
                'access network services. Do not generate patches, edit compiler source, change '
                'ISA/flags/workloads/target, or recommend hardware dispatch. Return only the '
                'requested JSON fields. Cite evidence only by the supplied integer indices.'
            ),
        )
        result = llm.prompt(json.dumps(packet, sort_keys=True), tools=[])
        if not result.success:
            raise RuntimeError('CHIA Codex structural proposal failed')
        return json.loads(result.result)


def make_record(seed: dict, local: dict, bindings: dict, draft: dict,
                model: str, created_at: datetime | None = None) -> dict:
    draft = _validate_draft(draft, len(seed['hypothesis']['evidence']))
    created = created_at or datetime.now(timezone.utc)
    created_text = created.astimezone(timezone.utc).isoformat().replace('+00:00', 'Z')
    safe_id = 'saturn-struct-' + created.strftime('%Y%m%dt%H%M%Sz') + '-' + uuid.uuid4().hex[:8]
    evidence = [seed['hypothesis']['evidence'][index]
                for index in dict.fromkeys(draft['evidence_indices'])]
    rationale = draft['rationale']
    record = {
        'schema_version': 1,
        'proposal_id': safe_id,
        'parent_proposal_id': seed['proposal_id'],
        'created_at': created_text,
        'proposer': {'agent_id': 'chia-codex-structural', 'model': model,
                     'reasoning_effort': 'high'},
        'target': seed['target'],
        'mechanism': draft['mechanism'],
        'hypothesis': {
            'claim': draft['claim'],
            'evidence': evidence,
            'falsification_conditions': draft['falsification_conditions'],
            'known_limits': draft['known_limits'],
        },
        'intervention': {
            'kind': 'structural',
            'description': draft['intervention']['description'],
            'scope': draft['intervention']['scope'],
            'patch_sha256': None,
            'controls': draft['intervention']['controls'],
        },
        'prediction': draft['prediction'],
        'lifecycle': {
            'stage': 'proposed',
            'validation': {
                name: {'status': 'not-run', 'evidence': []}
                for name in ('build', 'correctness', 'codegen', 'hardware')
            },
        },
        'reasoning_history': [{
            'agent_id': 'chia-codex-structural',
            'action': 'drafted a structural cost-model hypothesis',
            'rationale': rationale,
            'feedback': ('Seed evidence hashes: ' + json.dumps(bindings, sort_keys=True)
                         + '; prior V3 status: ' + local['status']),
            'revision': 'No patch was generated; proposal awaits source review.',
        }],
    }
    return validate_record(record)


def validate_output_dir(path: Path) -> Path:
    """Reject likely numeric feedback queues before making a model call."""
    out_dir = path.resolve()
    if out_dir.name != 'saturn-structural-proposals':
        raise ValueError('structural proposals require a dedicated saturn-structural-proposals directory')
    if not out_dir.exists():
        return out_dir
    if not out_dir.is_dir():
        raise ValueError('structural proposal output path is not a directory')
    if out_dir.stat().st_mode & 0o077:
        raise PermissionError('structural proposal output directory must be private (mode 0700)')
    if any((out_dir / marker).exists()
           for marker in ('.feedback.lock', '.feedback-journal.state', 'progress.json')):
        raise ValueError('structural output directory contains numeric feedback queue state')
    for profile in out_dir.glob('*.json'):
        try:
            record = json.loads(profile.read_text())
        except (OSError, json.JSONDecodeError) as error:
            raise ValueError('structural output directory contains an unreadable JSON record') from error
        if isinstance(record, dict) and (
                'changes' in record or 'candidate_id' in record
                or {'baseline', 'candidates'} <= set(record)):
            raise ValueError('structural output directory contains numeric feedback queue records')
    return out_dir


def propose(seed_path: Path, out_dir: Path, generate=codex_structural_draft,
            model: str | None = None) -> Path:
    seed, local, bindings = load_v3_seed(seed_path)
    out_dir = validate_output_dir(out_dir)
    selected_model = model or json.loads(
        Path(__file__).with_name('saturn_proposer_model.json').read_text())['model']
    packet = {
        'goal': 'Propose the next hardware-informed structural compiler-cost hypothesis for the fixed Saturn target.',
        'fixed_target': seed['target'],
        'prior_proposal': seed,
        'v3_local_validation': local,
        'evidence_bindings': bindings,
        'allowed_mechanisms': [
            'expected-width', 'active-vl', 'fp-arithmetic', 'integer-arithmetic',
            'indexed-strided-memory', 'contiguous-memory', 'segmented-memory',
            'permutation', 'scalar-vector-transfer', 'reduction', 'other',
        ],
        'output_contract': {
            'fields': [
                'mechanism', 'claim', 'evidence_indices', 'falsification_conditions',
                'known_limits', 'intervention', 'prediction', 'rationale',
            ],
            'evidence_indices': 'indices into prior_proposal.hypothesis.evidence only',
            'intervention': {'description': 'string', 'scope': ['string'], 'controls': ['string']},
            'prediction': {
                'cost_records': ['string'], 'vectorizer_decision': 'string',
                'code_generation': 'string',
                'performance_direction': ['improve', 'regress', 'neutral', 'unknown'],
            },
        },
    }
    draft = generate(packet, selected_model)
    record = make_record(seed, local, bindings, draft, selected_model)
    out_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
    if out_dir.stat().st_mode & 0o077:
        raise PermissionError('structural proposal output directory must be private (mode 0700)')
    out_path = out_dir / f"{record['proposal_id']}.json"
    fd, temporary_name = tempfile.mkstemp(prefix='.structural-proposal-', dir=out_dir)
    temporary_path = Path(temporary_name)
    try:
        os.fchmod(fd, 0o600)
        with os.fdopen(fd, 'w') as stream:
            json.dump(record, stream, indent=2)
            stream.write('\n')
            stream.flush()
            os.fsync(stream.fileno())
        os.link(temporary_path, out_path)
        temporary_path.unlink()
        directory_fd = os.open(out_dir, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(directory_fd)
        finally:
            os.close(directory_fd)
    finally:
        if temporary_path.exists():
            temporary_path.unlink()
    return out_path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seed-record', type=Path, required=True)
    parser.add_argument('--out-dir', type=Path, required=True)
    parser.add_argument('--model', help='Optional CHIA Codex model override')
    args = parser.parse_args()
    result = propose(args.seed_record, args.out_dir, model=args.model)
    print(result)


if __name__ == '__main__':
    main()
