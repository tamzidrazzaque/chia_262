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


def followup_draft():
    return {
        **draft(),
        'prior_prediction_assessment': 'inconclusive',
        'outcome_reasoning': 'The measured cycles are slower, but one run cannot establish a stable effect.',
    }


def evaluation_packet(prior_path):
    digest = 'a' * 64
    from examples.rocket_cost_model.saturn_spec.staging import CYCLE_PROTOCOL
    receipts = {}
    for role, cycles in (('candidate', 110), ('baseline', 100)):
        wrapper_sha = '4' * 64
        receipt = {
            'status': 'correct', 'backend': 'fpga',
            'workload_invocation_target_cycles': cycles,
            'executable_sha256': 'f' * 64 if role == 'candidate' else 'e' * 64,
            'target_cycle_counter': 'rdcycle', 'cycle_wrapper_sha256': wrapper_sha,
            'identity': {'role': role, 'protocol': CYCLE_PROTOCOL, 'cycle_wrapper_sha256': wrapper_sha,
                         'workload_sha256': '5' * 64, 'input_id': 'input-1',
                         'platform_sha256': '6' * 64},
        }
        name = f'{role}-receipt.json'
        (prior_path.parent / name).write_text(json.dumps(receipt))
        receipts[role] = (name, structural._sha256(prior_path.parent / name))
    return {
        'schema_version': 1,
        'prior_proposal_id': json.loads(prior_path.read_text())['proposal_id'],
        'prior_proposal_sha256': structural._sha256(prior_path),
        'patch_sha256': json.loads(prior_path.read_text())['intervention']['patch_sha256'],
        'compiler_sha256': 'b' * 64,
        'build_sha256': 'c' * 64,
        'gcc_trace': {'sha256': 'd' * 64, 'body_cost': 18,
                      'scalar_iteration_cost': 3, 'profitability_threshold': 8,
                      'vectorizer_decision': 'scalar'},
        'codegen_delta': {'baseline_elf_sha256': 'e' * 64,
                          'candidate_elf_sha256': 'f' * 64,
                          'summary': 'Candidate adds one vector loop.'},
        'correctness': {'status': 'passed', 'reference_output_sha256': '1' * 64},
        'cycles': {'candidate_cycles': 110, 'baseline_cycles': 100,
                   'candidate_receipt_sha256': receipts['candidate'][1],
                   'baseline_receipt_sha256': receipts['baseline'][1],
                   'candidate_receipt_path': receipts['candidate'][0],
                   'baseline_receipt_path': receipts['baseline'][0],
                   'candidate_role': 'candidate', 'baseline_role': 'baseline'},
        'limitations': ['Single paired sample; counter semantics are preliminary.'],
    }


class StructuralProposerTests(unittest.TestCase):
    def test_followup_is_bound_to_prior_and_requires_outcome_assessment(self):
        with TemporaryDirectory() as temp:
            out_dir = Path(temp) / 'saturn-structural-proposals'
            prior = json.loads(SEED.read_text())
            prior_path = Path(temp) / 'prior.json'
            prior_path.write_text(json.dumps(prior))
            evaluation_path = Path(temp) / 'evaluation.json'
            evaluation_path.write_text(json.dumps(evaluation_packet(prior_path)))
            seen = []
            output = structural.propose(prior_path, out_dir,
                lambda packet, _model: (seen.append(packet) or followup_draft()),
                model='test-model', prior_evaluation_path=evaluation_path)
            record = structural.load_record(output)
            self.assertEqual(record['parent_proposal_id'], prior['proposal_id'])
            self.assertIn('prior_evaluation', seen[0])
            self.assertIn('prior_prediction_assessment', seen[0]['output_contract']['fields'])
            self.assertIn('inconclusive', record['reasoning_history'][0]['feedback'])
            self.assertEqual(record['lifecycle']['stage'], 'proposed')

    def test_followup_accepts_generic_c_result_with_role_selectors(self):
        with TemporaryDirectory() as temp:
            prior_path = Path(temp) / 'prior.json'
            prior_path.write_text(SEED.read_text())
            packet = evaluation_packet(prior_path)
            generic = {
                'schema': 'saturn-generic-c-result-v1',
                'status': 'correct-clean-shutdown', 'clean_shutdown': True,
                'workload_id': 'tsvc-s116-cycle-v1', 'image_id': 'accepted-image-v1',
                'worker_id': 'worker-1',
                'timing_scope': 'microbenchmark target rdcycle; whole-boot count is context only',
                'target_cycles': {'saturn': {'raw_cycles': 110}, 'stock': {'raw_cycles': 100}},
                'variant_elf_sha256': {'saturn': 'f' * 64, 'stock': 'e' * 64},
            }
            result_path = Path(temp) / 'generic-result.json'
            result_path.write_text(json.dumps(generic))
            digest = structural._sha256(result_path)
            packet['cycles'].update(candidate_role='saturn', baseline_role='stock',
                candidate_receipt_path=result_path.name, baseline_receipt_path=result_path.name,
                candidate_receipt_sha256=digest, baseline_receipt_sha256=digest)
            evaluation_path = Path(temp) / 'evaluation.json'
            evaluation_path.write_text(json.dumps(packet))
            output = structural.propose(prior_path, Path(temp) / 'saturn-structural-proposals',
                lambda *_: followup_draft(), prior_evaluation_path=evaluation_path)
            self.assertEqual(structural.load_record(output)['parent_proposal_id'],
                             json.loads(prior_path.read_text())['proposal_id'])

    def test_generic_result_rejects_wrong_selected_elf(self):
        with TemporaryDirectory() as temp:
            prior_path = Path(temp) / 'prior.json'
            prior_path.write_text(SEED.read_text())
            packet = evaluation_packet(prior_path)
            generic = {
                'schema': 'saturn-generic-c-result-v1',
                'status': 'correct-clean-shutdown', 'clean_shutdown': True,
                'workload_id': 'tsvc-s116-cycle-v1', 'image_id': 'accepted-image-v1',
                'timing_scope': 'microbenchmark target rdcycle; whole-boot count is context only',
                'target_cycles': {'saturn': {'raw_cycles': 110}, 'stock': {'raw_cycles': 100}},
                'variant_elf_sha256': {'saturn': '0' * 64, 'stock': 'e' * 64},
            }
            result_path = Path(temp) / 'generic-result.json'
            result_path.write_text(json.dumps(generic))
            digest = structural._sha256(result_path)
            packet['cycles'].update(candidate_role='saturn', baseline_role='stock',
                candidate_receipt_path=result_path.name, baseline_receipt_path=result_path.name,
                candidate_receipt_sha256=digest, baseline_receipt_sha256=digest)
            evaluation_path = Path(temp) / 'evaluation.json'
            evaluation_path.write_text(json.dumps(packet))
            with self.assertRaisesRegex(ValueError, 'ELF hash'):
                structural.propose(prior_path, Path(temp) / 'saturn-structural-proposals',
                    lambda *_: self.fail('model called'), prior_evaluation_path=evaluation_path)

    def test_followup_rejects_wrong_prior_hash_before_model_call(self):
        with TemporaryDirectory() as temp:
            prior_path = Path(temp) / 'prior.json'
            prior_path.write_text(SEED.read_text())
            packet = evaluation_packet(prior_path)
            packet['prior_proposal_sha256'] = '0' * 64
            evaluation_path = Path(temp) / 'evaluation.json'
            evaluation_path.write_text(json.dumps(packet))
            called = []
            with self.assertRaisesRegex(ValueError, 'proposal hash'):
                structural.propose(prior_path, Path(temp) / 'saturn-structural-proposals',
                                   lambda *_: called.append(True),
                                   prior_evaluation_path=evaluation_path)
            self.assertEqual(called, [])

    def test_followup_rejects_tampered_cycle_receipt(self):
        with TemporaryDirectory() as temp:
            prior_path = Path(temp) / 'prior.json'
            prior_path.write_text(SEED.read_text())
            packet = evaluation_packet(prior_path)
            candidate_path = Path(temp) / packet['cycles']['candidate_receipt_path']
            candidate_path.write_text(candidate_path.read_text() + ' ')
            evaluation_path = Path(temp) / 'evaluation.json'
            evaluation_path.write_text(json.dumps(packet))
            with self.assertRaisesRegex(ValueError, 'candidate receipt content hash'):
                structural.propose(prior_path, Path(temp) / 'saturn-structural-proposals',
                                   lambda *_: self.fail('model called'),
                                   prior_evaluation_path=evaluation_path)

    def test_followup_rejects_receipt_cycle_or_pair_mismatch(self):
        with TemporaryDirectory() as temp:
            prior_path = Path(temp) / 'prior.json'
            prior_path.write_text(SEED.read_text())
            packet = evaluation_packet(prior_path)
            candidate_path = Path(temp) / packet['cycles']['candidate_receipt_path']
            receipt = json.loads(candidate_path.read_text())
            receipt['workload_invocation_target_cycles'] = 111
            candidate_path.write_text(json.dumps(receipt))
            packet['cycles']['candidate_receipt_sha256'] = structural._sha256(candidate_path)
            evaluation_path = Path(temp) / 'evaluation.json'
            evaluation_path.write_text(json.dumps(packet))
            with self.assertRaisesRegex(ValueError, 'cycles differ'):
                structural.propose(prior_path, Path(temp) / 'saturn-structural-proposals',
                                   lambda *_: self.fail('model called'),
                                   prior_evaluation_path=evaluation_path)

    def test_followup_rejects_pair_identity_mismatch(self):
        with TemporaryDirectory() as temp:
            prior_path = Path(temp) / 'prior.json'
            prior_path.write_text(SEED.read_text())
            packet = evaluation_packet(prior_path)
            candidate_path = Path(temp) / packet['cycles']['candidate_receipt_path']
            receipt = json.loads(candidate_path.read_text())
            receipt['identity']['input_id'] = 'different-input'
            candidate_path.write_text(json.dumps(receipt))
            packet['cycles']['candidate_receipt_sha256'] = structural._sha256(candidate_path)
            evaluation_path = Path(temp) / 'evaluation.json'
            evaluation_path.write_text(json.dumps(packet))
            with self.assertRaisesRegex(ValueError, 'differ in input_id'):
                structural.propose(prior_path, Path(temp) / 'saturn-structural-proposals',
                                   lambda *_: self.fail('model called'),
                                   prior_evaluation_path=evaluation_path)

    def test_followup_requires_prediction_assessment(self):
        invalid = draft()
        with self.assertRaisesRegex(ValueError, 'assess the prior prediction'):
            structural.make_record({'proposal_id': 'prior', 'target': {}, 'hypothesis': {'evidence': []}},
                {}, {}, invalid, 'test', outcome={'packet_sha256': 'a' * 64,
                    'assessment': None, 'reasoning': None})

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
