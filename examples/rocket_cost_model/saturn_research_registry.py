"""Hash-bound mechanism history and conservative duplicate checks for Saturn CHIA."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re


_REPO_ROOT = Path(__file__).resolve().parents[2]
_CHARACTERIZATION_ROOT = 'examples/rocket_cost_model/hardware_review/characterization'
_EVIDENCE_ROOT = _REPO_ROOT / 'examples/rocket_cost_model'
_NOVELTY = {'new', 'refinement', 'generalization', 'replication', 'revisit'}


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def _repo_file(relative: str, *, root: Path, label: str,
               suffixes: set[str]) -> tuple[Path, str]:
    if not isinstance(relative, str) or not relative or '\\' in relative:
        raise ValueError(f'{label} path must be repo-relative POSIX text')
    requested = Path(relative)
    if requested.is_absolute() or any(part in ('', '.', '..') for part in requested.parts):
        raise ValueError(f'{label} path must not contain traversal')
    candidate = _REPO_ROOT
    for part in requested.parts:
        candidate /= part
        if candidate.is_symlink():
            raise ValueError(f'{label} path must not traverse symlinks')
    try:
        resolved = candidate.resolve(strict=True)
        resolved.relative_to(root.resolve())
    except (OSError, ValueError) as error:
        raise ValueError(f'{label} path escapes its allowed repository area') from error
    if not resolved.is_file() or resolved.suffix not in suffixes:
        raise ValueError(f'{label} must be an allowed regular file')
    return resolved, requested.as_posix()


def load_registry(path: Path) -> tuple[dict, dict]:
    """Load a registry and verify every referenced evidence digest."""
    if not isinstance(path, Path):
        raise ValueError('registry path must be a repo-relative Path')
    registry_path, locator = _repo_file(
        path.as_posix(), root=_REPO_ROOT / _CHARACTERIZATION_ROOT,
        label='research registry', suffixes={'.json'})
    try:
        registry = json.loads(registry_path.read_text())
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise ValueError('research registry must be valid JSON') from error
    if not isinstance(registry, dict) or set(registry) != {
            'schema_version', 'registry_id', 'entries'} \
            or registry['schema_version'] != 1 \
            or not isinstance(registry['registry_id'], str) or not registry['registry_id'] \
            or not isinstance(registry['entries'], list):
        raise ValueError('research registry has an unsupported schema')
    identifiers = set()
    mechanism_keys = set()
    for entry in registry['entries']:
        if not isinstance(entry, dict) or set(entry) != {
                'id', 'mechanism_key', 'status', 'summary', 'aliases',
                'parameters', 'evidence'}:
            raise ValueError('research registry entry has unexpected fields')
        if not isinstance(entry['id'], str) or not re.fullmatch(r'[a-z0-9][a-z0-9._-]{2,80}', entry['id']) \
                or entry['id'] in identifiers:
            raise ValueError('research registry IDs must be unique safe identifiers')
        identifiers.add(entry['id'])
        if not isinstance(entry['mechanism_key'], str) or not re.fullmatch(
                r'[a-z0-9][a-z0-9._-]{2,100}', entry['mechanism_key']):
            raise ValueError('research registry mechanism key is invalid')
        mechanism_keys.add(entry['mechanism_key'])
        if not isinstance(entry['status'], str) or not entry['status'] \
                or not isinstance(entry['summary'], str) or len(entry['summary']) < 10:
            raise ValueError('research registry status and summary are required')
        if not isinstance(entry['aliases'], list) or any(
                not isinstance(alias, str) or len(alias.strip()) < 5 for alias in entry['aliases']):
            raise ValueError('research registry aliases must be descriptive strings')
        if not isinstance(entry['parameters'], list):
            raise ValueError('research registry parameters must be an array')
        for parameter in entry['parameters']:
            if not isinstance(parameter, dict) or set(parameter) != {
                    'name', 'baseline', 'candidate'}:
                raise ValueError('research registry parameter signature is malformed')
            if not isinstance(parameter['name'], str) or type(parameter['baseline']) not in (int, float) \
                    or type(parameter['candidate']) not in (int, float):
                raise ValueError('research registry parameter signature has invalid values')
        if not isinstance(entry['evidence'], list) or not entry['evidence']:
            raise ValueError('each registry entry requires evidence references')
        for evidence in entry['evidence']:
            if not isinstance(evidence, dict) or set(evidence) != {'path', 'sha256'} \
                    or not isinstance(evidence['sha256'], str) \
                    or re.fullmatch(r'[a-f0-9]{64}', evidence['sha256']) is None:
                raise ValueError('registry evidence reference is malformed')
            evidence_path, _ = _repo_file(
                evidence['path'], root=_EVIDENCE_ROOT,
                label='registry evidence', suffixes={'.json', '.md'})
            if _sha256(evidence_path) != evidence['sha256']:
                raise ValueError(f"research registry evidence hash mismatch: {evidence['path']}")
    return registry, {'path': locator, 'sha256': _sha256(registry_path)}


def _normalize(text: str) -> str:
    return ' '.join(re.findall(r'[a-z0-9]+', text.lower()))


def validate_classification(draft: dict, registry: dict) -> dict:
    """Require an explicit novelty class and reject known semantic duplicates.

    A canonical mechanism key makes paraphrasing insufficient to evade an
    exact duplicate. Alias matches are deliberately conservative: they reject
    a claim of novelty only when a curated, mechanism-specific phrase appears.
    """
    classification = draft.get('research_classification')
    if not isinstance(classification, dict) or set(classification) != {
            'novelty', 'mechanism_key', 'related_registry_ids', 'reason'}:
        raise ValueError('proposal requires a structured research_classification')
    novelty = classification['novelty']
    key = classification['mechanism_key']
    related = classification['related_registry_ids']
    reason = classification['reason']
    if not isinstance(novelty, str) or novelty not in _NOVELTY \
            or not isinstance(key, str) or not re.fullmatch(
            r'[a-z0-9][a-z0-9._-]{2,100}', key):
        raise ValueError('proposal research classification is invalid')
    if not isinstance(related, list) or any(not isinstance(item, str) for item in related) \
            or len(set(related)) != len(related):
        raise ValueError('related registry IDs must be a unique string array')
    if not isinstance(reason, str) or len(reason.strip()) < 20:
        raise ValueError('research classification requires a substantive reason')

    entries = registry['entries']
    by_id = {entry['id']: entry for entry in entries}
    if any(item not in by_id for item in related):
        raise ValueError('proposal references an unknown research registry ID')
    same_key = [entry for entry in entries if entry['mechanism_key'] == key]
    if novelty == 'new':
        if same_key or related:
            raise ValueError('proposal labels an existing mechanism as new; classify its relationship')
    elif not related:
        raise ValueError('non-new proposal must cite related registry entries')
    elif same_key and not any(entry['id'] in related for entry in same_key):
        raise ValueError('proposal must cite the existing record for its mechanism key')

    intervention = draft.get('intervention')
    prediction = draft.get('prediction')
    if not isinstance(intervention, dict) or not isinstance(prediction, dict):
        raise ValueError('proposal intervention and prediction must be objects')
    text_fields = [draft.get('claim', ''), draft.get('rationale', ''),
                   intervention.get('description', ''), *intervention.get('scope', []),
                   *prediction.get('cost_records', [])]
    if any(not isinstance(item, str) for item in text_fields):
        raise ValueError('proposal text fields must be strings')
    searchable = _normalize(' '.join(text_fields))
    alias_overlaps = []
    for entry in entries:
        if any(_normalize(alias) in searchable for alias in entry['aliases']):
            alias_overlaps.append(entry['id'])
    if novelty == 'new' and alias_overlaps:
        raise ValueError('proposal text matches a known mechanism alias; classify as refinement/generalization')
    if alias_overlaps and not set(alias_overlaps).issubset(related):
        raise ValueError('proposal must cite all registry entries matching its mechanism aliases')

    parameters = intervention.get('parameters', [])
    exact_parameter_matches = []
    if parameters:
        signatures = {(item['name'], item['baseline'], item['candidate'])
                      for item in parameters}
        for entry in entries:
            prior_signatures = {(item['name'], item['baseline'], item['candidate'])
                                 for item in entry['parameters']}
            if signatures.intersection(prior_signatures):
                exact_parameter_matches.append(entry['id'])
    if novelty == 'new' and exact_parameter_matches:
        raise ValueError('proposal repeats an existing numerical parameter signature')
    if exact_parameter_matches and not set(exact_parameter_matches).issubset(related):
        raise ValueError('proposal must cite registry entries with the same parameter signature')
    if novelty in {'refinement', 'generalization', 'replication', 'revisit'} \
            and exact_parameter_matches and not set(exact_parameter_matches).intersection(related):
        raise ValueError('repeated numerical values require an explicit relationship to prior evidence')
    return {
        **classification,
        'matched_alias_entries': sorted(alias_overlaps),
        'matched_parameter_entries': sorted(exact_parameter_matches),
    }
