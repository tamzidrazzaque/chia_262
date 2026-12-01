"""Structural proposal generation is isolated from numeric search and execution."""

import json
from datetime import datetime, timezone
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import types
import unittest
from unittest.mock import patch

from examples.rocket_cost_model import saturn_structural_proposer as structural


SEED = (Path(__file__).parents[1] / 'candidates'
        / 'saturn-vlen256-indexed-memory-v3' / 'structural-proposal.json')


def draft():
    return {
        'mechanism': 'permutation',
        'claim': 'GCC charges distinct slide and register-gather lowerings as one permute cost.',
        'evidence_indices': [1, 2],
        'falsification_conditions': ['The affected selectors lower to the same cost path.'],
        'known_limits': ['The seed contains no dynamic hotness data for NAB slides.'],
        'intervention': {
            'description': 'Distinguish slide progress from register gather in vectorizer costing.',
            'scope': ['Fixed Saturn tune only'],
            'controls': ['Keep ISA and scalable-vector semantics unchanged'],
        },
        'prediction': {
            'cost_records': ['vec_perm cost record for slide selector'],
            'vectorizer_decision': 'Change only the profitability estimate for the targeted selector.',
            'code_generation': 'Code generation changes only if a loop crosses the profitability boundary.',
            'performance_direction': 'unknown',
        },
        'rationale': 'Prior evidence suggests materially different progress mechanisms.',
    }


class StructuralProposerTests(unittest.TestCase):
    def test_generates_schema_validated_record_without_hardware_gate(self):
        with TemporaryDirectory() as temp:
            seen = []
            def generate(packet, model):
                seen.append((packet, model))
                return draft()
            out_dir = Path(temp) / 'saturn-structural-proposals'
            output = structural.propose(SEED, out_dir, generate, model='test-model')
            record = structural.load_record(output)
            self.assertEqual(record['parent_proposal_id'], 'saturn-indexed-memory-v3')
            self.assertEqual(record['proposer']['model'], 'test-model')
            self.assertEqual(record['target']['config'], 'FireSimREFV256D128RocketConfig')
            self.assertEqual(record['intervention']['kind'], 'structural')
            self.assertIsNone(record['intervention']['patch_sha256'])
            self.assertEqual(record['lifecycle']['stage'], 'proposed')
            self.assertEqual(record['lifecycle']['validation']['hardware']['status'], 'not-run')
            self.assertEqual(len(record['hypothesis']['evidence']), 2)
            self.assertIn('v3_local_validation', seen[0][0])
            self.assertEqual(seen[0][1], 'test-model')
            self.assertEqual(output.stat().st_mode & 0o777, 0o600)
            self.assertEqual(output.parent.stat().st_mode & 0o777, 0o700)

    def test_rejects_modified_v3_patch_binding(self):
        with TemporaryDirectory() as temp:
            candidate = Path(temp) / 'candidate'
            candidate.mkdir()
            source = SEED.parent
            for name in ('structural-proposal.json', 'local-validation.json', 'indexed-memory-v3.patch'):
                shutil.copy2(source / name, candidate / name)
            with (candidate / 'indexed-memory-v3.patch').open('ab') as stream:
                stream.write(b'changed')
            with self.assertRaisesRegex(ValueError, 'patch hash'):
                structural.load_v3_seed(candidate / 'structural-proposal.json')

    def test_rejects_modified_local_validation_binding(self):
        with TemporaryDirectory() as temp:
            candidate = Path(temp) / 'candidate'
            candidate.mkdir()
            source = SEED.parent
            for name in ('structural-proposal.json', 'local-validation.json', 'indexed-memory-v3.patch'):
                shutil.copy2(source / name, candidate / name)
            with (candidate / 'local-validation.json').open('ab') as stream:
                stream.write(b'changed')
            with self.assertRaisesRegex(ValueError, 'local validation hash'):
                structural.load_v3_seed(candidate / 'structural-proposal.json')

    def test_rejects_compiler_hashes_not_bound_to_seed_evidence(self):
        with TemporaryDirectory() as temp:
            candidate = Path(temp) / 'candidate'
            candidate.mkdir()
            source = SEED.parent
            for name in ('structural-proposal.json', 'local-validation.json', 'indexed-memory-v3.patch'):
                shutil.copy2(source / name, candidate / name)
            record_path = candidate / 'structural-proposal.json'
            record = json.loads(record_path.read_text())
            evidence = next(item for item in record['hypothesis']['evidence']
                            if item['locator'].endswith('/path-scope-audit.md'))
            evidence['revision'] = 'V3 compiler substituted; width-only compiler substituted'
            record_path.write_text(json.dumps(record))
            with self.assertRaisesRegex(ValueError, 'compiler hashes'):
                structural.load_v3_seed(record_path)

    def test_rejects_invalid_evidence_index_and_nonstructural_intervention(self):
        invalid = draft()
        invalid['evidence_indices'] = [999]
        with self.assertRaisesRegex(ValueError, 'unknown seed evidence'):
            structural._validate_draft(invalid, 5)
        invalid = draft()
        invalid['intervention']['patch_sha256'] = 'a' * 64
        with self.assertRaisesRegex(ValueError, 'only description'):
            structural._validate_draft(invalid, 5)

    def test_never_overwrites_existing_output(self):
        with TemporaryDirectory() as temp:
            out = Path(temp) / 'saturn-structural-proposals'
            fixed = datetime(2026, 12, 1, 12, 0, tzinfo=timezone.utc)
            class FixedDateTime:
                @staticmethod
                def now(_tz=None):
                    return fixed
            with patch.object(structural, 'datetime', FixedDateTime), \
                    patch.object(structural.uuid, 'uuid4', return_value=types.SimpleNamespace(hex='ab12cd34' * 4)):
                first = structural.propose(SEED, out, lambda *_: draft())
            first.write_text(json.dumps({'keep': 'preserve'}))
            with patch.object(structural, 'datetime', FixedDateTime), \
                    patch.object(structural.uuid, 'uuid4', return_value=types.SimpleNamespace(hex='ab12cd34' * 4)):
                with self.assertRaises(FileExistsError):
                    structural.propose(SEED, out, lambda *_: draft())
            self.assertEqual(json.loads(first.read_text()), {'keep': 'preserve'})

    def test_rejects_numeric_queue_directory(self):
        with TemporaryDirectory() as temp:
            out = Path(temp) / 'saturn-structural-proposals'
            out.mkdir(mode=0o700)
            (out / '.feedback.lock').touch()
            called = []
            with self.assertRaisesRegex(ValueError, 'numeric feedback queue state'):
                structural.propose(SEED, out, lambda *_: called.append(True))
            self.assertEqual(called, [])

    def test_rejects_numeric_profile_without_calling_model(self):
        with TemporaryDirectory() as temp:
            out = Path(temp) / 'saturn-structural-proposals'
            out.mkdir(mode=0o700)
            (out / '3.7.json').write_text(json.dumps({'candidate_id': '3.7', 'changes': {}}))
            called = []
            with self.assertRaisesRegex(ValueError, 'numeric feedback queue records'):
                structural.propose(SEED, out, lambda *_: called.append(True))
            self.assertEqual(called, [])

    def test_rejects_unreadable_json_before_calling_model(self):
        with TemporaryDirectory() as temp:
            out = Path(temp) / 'saturn-structural-proposals'
            out.mkdir(mode=0o700)
            (out / 'partial.json').write_text('{')
            called = []
            with self.assertRaisesRegex(ValueError, 'unreadable JSON'):
                structural.propose(SEED, out, lambda *_: called.append(True))
            self.assertEqual(called, [])

    def test_codex_call_is_tool_free_and_confined(self):
        selected = []
        prompt_calls = []
        class FakeCodex:
            def __init__(self, **kwargs):
                selected.append(kwargs)
            def prompt(self, *_args, **kwargs):
                prompt_calls.append(kwargs)
                return types.SimpleNamespace(success=True, result=json.dumps(draft()))
        fake = FakeCodex
        with patch.dict('sys.modules', {'chia.models.codex': types.SimpleNamespace(CodexLLM=fake)}):
            result = structural.codex_structural_draft({'evidence': []}, model='test-model')
        self.assertEqual(result['mechanism'], 'permutation')
        self.assertEqual(selected[0]['model'], 'test-model')
        self.assertEqual(selected[0]['sandbox'], 'read-only')
        self.assertFalse(selected[0]['dangerously_bypass_approvals_and_sandbox'])
        self.assertEqual(selected[0]['extra_cli_args'], ['--disable', 'shell_tool', '--disable', 'unified_exec'])
        self.assertEqual(prompt_calls, [{'tools': []}])


if __name__ == '__main__':
    unittest.main()
