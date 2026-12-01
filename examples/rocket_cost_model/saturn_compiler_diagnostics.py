"""Reduce private GCC vectorizer dumps to bounded, path-free cost evidence."""

from __future__ import annotations

import hashlib
from pathlib import Path
import re

_COST = re.compile(
    r"(?P<source>[^\s:]+\.c):(?P<line>[0-9]+):[0-9]+:\s+"
    r"(?P<kind>missed|note):\s+cost model: the vector iteration cost = "
    r"(?P<vector>[0-9]+) divided by the scalar iteration cost = (?P<scalar>[0-9]+) "
    r"is (?P<comparison>greater or equal|less than)(?:\s+to)?\s+the vectorization factor = (?P<vf>[0-9]+)\."
)


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def summarize_vectorizer_dumps(paths: list[Path], limit: int = 12) -> dict:
    """Return distinct cost decisions nearest their profitability boundary."""
    if type(limit) is not int or not 1 <= limit <= 32:
        raise ValueError('diagnostic record limit must be 1..32')
    dumps = [Path(path) for path in paths]
    if any(path.is_symlink() or not path.is_file() for path in dumps):
        raise ValueError('GCC diagnostics must be regular private dump files')
    all_bytes = b''.join(path.read_bytes() for path in sorted(dumps))
    unique = {}
    for path in dumps:
        text = path.read_text(errors='strict')
        for match in _COST.finditer(text):
            item = match.groupdict()
            vector, scalar, vf = (int(item[name]) for name in ('vector', 'scalar', 'vf'))
            if scalar == 0 or vf == 0:
                continue
            margin = vector - scalar * vf
            record = {'source': Path(item['source']).name, 'line': int(item['line']),
                      'vector_iteration_cost': vector, 'scalar_iteration_cost': scalar,
                      'estimated_vf': vf, 'margin_to_boundary': margin,
                      'decision': 'rejected' if item['comparison'] == 'greater or equal' else 'selected'}
            key = tuple(record.values())
            unique[key] = record
    records = sorted(unique.values(), key=lambda item: (
        abs(item['margin_to_boundary']), item['source'], item['line'], item['decision']))
    counts = {'selected': sum(x['decision'] == 'selected' for x in records),
              'rejected': sum(x['decision'] == 'rejected' for x in records)}
    nearest = records[:limit]
    return {
        'cost_trace': {'schema': 'gcc-vect-cost-trace-v1',
                       'dump_sha256': _sha(all_bytes), 'dump_count': len(dumps),
                       'unique_cost_decisions': len(records), 'decision_counts': counts,
                       'nearest_decisions': nearest},
        'profitability_boundary': {'rule': 'vector_iteration_cost < scalar_iteration_cost * estimated_vf',
            'nearest_margins': [x['margin_to_boundary'] for x in nearest],
            'nearest_decisions': nearest},
    }


def summarize_spec_build(spec_dir: Path, benchmark: str, diagnostic_label: str) -> dict:
    """Read dumps from only the requested benchmark's diagnostic build tree."""
    build_root = Path(spec_dir) / 'benchspec/CPU' / benchmark / 'build'
    prefix = f'build_base_{diagnostic_label}-64.'
    trees = sorted(path for path in build_root.glob(prefix + '*') if path.is_dir())
    if not trees:
        raise FileNotFoundError('diagnostic SPEC build directory is absent')
    dumps = sorted(path for tree in trees for path in tree.rglob('*.vect')
                   if path.is_file() and not path.is_symlink())
    if not dumps:
        raise FileNotFoundError('GCC emitted no vectorizer detail dumps')
    return summarize_vectorizer_dumps(dumps)
