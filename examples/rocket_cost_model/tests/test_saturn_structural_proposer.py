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
            'kind': 'structural',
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


def stride176_result():
    role_hashes = {'scalar_and_x2_exact': 'e' * 64, 'saturn_x1': 'f' * 64,
                   'rocket': '9' * 64}
    return {
        'schema': 'saturn-stride176-compiler-target-result-v1',
        'status': 'partial-target-result-correct-scalar-and-x1-rocket-failed',
        'target': {'configuration': 'FireSimREFV256D128RocketConfig',
                   'agfi': 'agfi-012e92467d7d2149a', 'driver_sha256': '8' * 64,
                   'vlen_bits': 256, 'dlen_bits': 128},
        'provenance': {'workload_id': 'memory-stride176-cycle-v1',
                       'elf_sha256': role_hashes,
                       'captured_stdout_sha256': {key: 'a' * 64 for key in role_hashes}},
        'measurement': {'counter': 'rdcycle', 'raw_cycles_primary': True,
                        'calls_per_sample': 4096, 'trials_per_trip_count': 7,
                        'trip_counts': [1, 2, 4, 8, 16],
                        'metric': 'raw target cycles per kernel call',
                        'repeat_scope': 'seven alternating raw/control trials within one FireSim run'},
        'correctness_and_collection': {
            'clean_shutdown': True, 'scalar_status': 0, 'scalar_valid_rows': 35,
            'saturn_x1_status': 0, 'saturn_x1_valid_rows': 35,
            'rocket_status': 2, 'rocket_rows_before_failure': 33},
        'roles': {
            'scalar_and_x2_exact': {'rows': [
                {'n': n, 'median_raw_cycles_per_call': 39.006 if n == 8 else 73.006}
                for n in [1, 2, 4, 8, 16]]},
            'saturn_x1': {'rows': [
                {'n': n, 'median_raw_cycles_per_call': 109.02 if n == 8 else 160.538}
                for n in [1, 2, 4, 8, 16]]},
            'rocket': {'rows': []},
        },
    }


def stride176_packet(prior_path, result_path):
    packet = evaluation_packet(prior_path)
    packet['cycles'].update(candidate_cycles=109.02, baseline_cycles=39.006,
        candidate_receipt_path=result_path.name, baseline_receipt_path=result_path.name,
        candidate_receipt_sha256=structural._sha256(result_path),
        baseline_receipt_sha256=structural._sha256(result_path),
        candidate_role='saturn_x1', baseline_role='scalar_and_x2_exact', trip_count=8)
    packet['codegen_delta'].update(candidate_elf_sha256='f' * 64,
                                   baseline_elf_sha256='e' * 64)
    return packet


class StructuralProposerTests(unittest.TestCase):
    def test_integrated_registry_accepts_only_append_only_extensions(self):
        pinned_path = Path(
            'examples/rocket_cost_model/hardware_review/characterization/'
            'saturn-research-registry-v45.json')
        latest_path = Path(
            'examples/rocket_cost_model/hardware_review/characterization/'
            'saturn-research-registry-v47.json')
        pinned, _ = structural.load_registry(pinned_path)
        latest, _ = structural.load_registry(latest_path)
        structural.validate_registry_extension(pinned, latest)

        modified = json.loads(json.dumps(latest))
        modified['entries'][0]['summary'] += ' modified'
        with self.assertRaisesRegex(ValueError, 'not an append-only extension'):
            structural.validate_registry_extension(pinned, modified)

        reordered = json.loads(json.dumps(latest))
        reordered['entries'][0], reordered['entries'][1] = (
            reordered['entries'][1], reordered['entries'][0])
        with self.assertRaisesRegex(ValueError, 'not an append-only extension'):
            structural.validate_registry_extension(pinned, reordered)

        truncated = json.loads(json.dumps(latest))
        truncated['entries'] = truncated['entries'][:len(pinned['entries']) - 1]
        with self.assertRaisesRegex(ValueError, 'not an append-only extension'):
            structural.validate_registry_extension(pinned, truncated)

        wrong_schema = json.loads(json.dumps(latest))
        wrong_schema['schema_version'] += 1
        with self.assertRaisesRegex(ValueError, 'schema differs'):
            structural.validate_registry_extension(pinned, wrong_schema)

    def test_integrated_model_is_explicit_parent_and_context_is_hash_bound(self):
        base = Path('examples/rocket_cost_model')
        context_manifest = Path(
            'examples/rocket_cost_model/hardware_review/characterization/'
            'saturn-integrated-chia-v1-context-manifest-20261207.json')
        model_path = base / 'candidates/saturn-integrated-chia-v1/model.json'
        registry_path = Path(
            'examples/rocket_cost_model/hardware_review/characterization/'
            'saturn-research-registry-v20.json')
        with TemporaryDirectory() as temporary:
            observed = {}

            def generate(packet, _model):
                observed.update(packet)
                return {
                    'mechanism': 'direct-strided-memory',
                    'claim': 'Existing direct-strided entry charge does not yet model loop-body demand.',
                    'evidence_indices': [0],
                    'falsification_conditions': ['Matched body-demand controls show no codegen boundary change.'],
                    'known_limits': ['The mixed-loop interaction has QEMU correctness only and no target timing.'],
                    'intervention': {
                        'kind': 'structural',
                        'description': 'Separate startup from recurring strided memory service cost.',
                        'scope': ['Fixed Saturn VLEN256/DLEN128 tune'],
                        'controls': ['Keep the integrated V1 profile frozen as parent'],
                    },
                    'prediction': {
                        'cost_records': ['Direct-strided vectorizer body and startup records'],
                        'vectorizer_decision': 'May alter a profitability boundary when body demand is high.',
                        'code_generation': 'Only affected loops near the profitability boundary should change.',
                        'performance_direction': 'unknown',
                    },
                    'rationale': 'This is a falsifiable refinement of V1, not a measured performance claim.',
                    'research_classification': {
                        'novelty': 'refinement',
                        'mechanism_key': 'memory.direct_strided.entry_cost',
                        'related_registry_ids': ['direct-strided-entry-cost-boundary'],
                        'reason': 'Refines a registered entry-cost mechanism using a new mixed-kernel interaction trace.',
                    },
                }

            output = structural.propose(
                SEED, Path(temporary) / 'saturn-structural-proposals', generate=generate,
                supplemental_evidence_manifest=context_manifest,
                research_registry_path=registry_path,
                integrated_model_path=model_path)
            record = structural.load_record(output)
            self.assertIsNone(record['parent_proposal_id'])
            self.assertEqual(record['parent_model_id'], 'saturn-integrated-chia-v1')
            self.assertEqual(observed['current_integrated_model']['model_id'],
                             'saturn-integrated-chia-v1')
            self.assertIn('integrated_context_snapshot_sha256', observed['evidence_bindings'])
            pending_div = next(item for item in observed['open_parameter_candidates']
                               if item['registry_id'] == 'divrem-element-cost3-integrated-v1-refinement')
            self.assertEqual(pending_div['parameters'], [{
                'name': 'riscv-saturn-int-div-element-cost',
                'baseline': 4,
                'candidate': 3,
            }])
            self.assertIn('do not repeat an exact parameter signature',
                          observed['output_contract']['research_classification']['rule'].lower())
            self.assertEqual(record['hypothesis']['evidence'][0]['locator'],
                             'examples/rocket_cost_model/hardware_review/characterization/'
                             'saturn-integrated-chia-v1-context-20261207.json')

    def test_comprehensive_v2_is_hash_bound_active_chia_parent(self):
        base = Path('examples/rocket_cost_model')
        context_manifest = Path(
            'examples/rocket_cost_model/hardware_review/characterization/'
            'saturn-comprehensive-v2-context-round16-round14-review-20261207-manifest.json')
        model_path = base / 'candidates/saturn-comprehensive-v2/model.json'
        registry_path = Path(
            'examples/rocket_cost_model/hardware_review/characterization/'
            'saturn-research-registry-v45.json')
        with TemporaryDirectory() as temporary:
            observed = {}

            def generate(packet, _model):
                observed.update(packet)
                return {
                    'mechanism': 'other',
                    'claim': 'The broad compiler screen is cost-sensitive but emits unchanged TSVC instructions.',
                    'evidence_indices': [0, 1],
                    'falsification_conditions': [
                        'Matched component ablations show no independent profitability or code-generation effect.'],
                    'known_limits': [
                        'The selected V2 profile has no target timing and the full TSVC assembly is unchanged.'],
                    'intervention': {
                        'kind': 'measurement-only',
                        'description': 'Select a fixed-suite kernel with a final-code difference under an existing V2 ablation.',
                        'scope': ['Use the complete V2 profile as the active parent and preserve all controls.'],
                        'controls': ['Compare stock, Saturn parent, Integrated V1, V2, and the named ablation.'],
                    },
                    'prediction': {
                        'cost_records': ['Integrated V2 operation-class and vector-width profitability records.'],
                        'vectorizer_decision': 'The selected kernel must show a trace and final-code difference before target admission.',
                        'code_generation': 'No difference is expected for byte-identical role binaries.',
                        'performance_direction': 'unknown',
                    },
                    'rationale': 'The full portable TSVC screen found no final instruction changes, so target timing those same binaries cannot test the selected model. A bounded local ablation screen is required to identify an informative matched target candidate.',
                    'research_classification': {
                        'novelty': 'refinement',
                        'mechanism_key': 'integrated.comprehensive_v2_profile',
                        'related_registry_ids': ['comprehensive-v2-modular-integrated-profile'],
                        'reason': 'This refines evaluation of the registered whole-model profile by screening ablations before committing hardware resources.',
                    },
                }

            output = structural.propose(
                SEED, Path(temporary) / 'saturn-structural-proposals', generate=generate,
                supplemental_evidence_manifest=context_manifest,
                research_registry_path=registry_path,
                integrated_model_path=model_path)
            record = structural.load_record(output)
            self.assertEqual(record['parent_model_id'], 'saturn-comprehensive-v2-experimental')
            self.assertEqual(observed['current_integrated_model']['model_id'],
                             'saturn-comprehensive-v2-experimental')
            self.assertIn('complete_model_definition', observed['current_integrated_model'])
            self.assertEqual(len(observed['current_integrated_model']['profiles']), 10)
            self.assertIn('contiguous_extra_beat_sensitivity',
                          observed['current_integrated_model']['profiles'])
            self.assertIn('contiguous_store_extra_beat_4',
                          observed['current_integrated_model']['profiles'])
            self.assertIn('all_implemented_mechanisms_diagnostic',
                          observed['current_integrated_model']['profiles'])
            self.assertIn('segmented_nf2_load_residual_1',
                          observed['current_integrated_model']['profiles'])
            self.assertIn('fp_div_element_8_boundary',
                          observed['current_integrated_model']['profiles'])
            self.assertIn('fp_div_cost_boundary_screen',
                          observed['current_integrated_model']['evaluation_record'])
            self.assertIn('segmented_nf2_group_propagation_screen',
                          observed['current_integrated_model']['evaluation_record'])
            self.assertIn('round12_segmented_group_propagation_proposal',
                          observed['current_integrated_model']['evaluation_record'])
            self.assertIn('fp_div_boundary_qemu_correctness',
                          observed['current_integrated_model']['evaluation_record'])
            self.assertIn('segmented_nf2_qemu_correctness',
                          observed['current_integrated_model']['evaluation_record'])
            self.assertIn('chia_round14_fp_div_measurement_review',
                          observed['current_integrated_model']['evaluation_record'])
            self.assertIn('integrated_context_snapshot_sha256', observed['evidence_bindings'])
            self.assertIn('fixed mixed benchmark suite', observed['optimization_objective'])
            self.assertIn('revise or reject earlier hypotheses', observed['iteration_learning_policy'])
            self.assertIn('Do not propose a third same-format FP operation-class toggle',
                          observed['iteration_learning_policy'])
            self.assertIn('reproduced the N23/N24 vectorization boundary',
                          observed['iteration_learning_policy'])
            self.assertEqual(record['hypothesis']['evidence'][0]['locator'],
                             'examples/rocket_cost_model/hardware_review/characterization/'
                             'saturn-comprehensive-v2-context-round16-round14-review-20261207.json')

    def test_local_feedback_can_refine_a_proposal_under_the_same_integrated_parent(self):
        base = Path('examples/rocket_cost_model')
        proposal_path = base / 'hardware_review/characterization/' \
            'chia-comprehensive-v2-round6-contiguous-beat-proposal-20261207.json'
        local_evaluation = base / 'hardware_review/characterization/' \
            'chia-comprehensive-v2-round6-contiguous-beat-local-evaluation-20261207.json'
        context_manifest = Path(
            'examples/rocket_cost_model/hardware_review/characterization/'
            'saturn-comprehensive-v2-context-round16-round14-review-20261207-manifest.json')
        registry = Path(
            'examples/rocket_cost_model/hardware_review/characterization/'
            'saturn-research-registry-v45.json')
        model_path = base / 'candidates/saturn-comprehensive-v2/model.json'
        evaluation, evaluation_sha = structural.load_prior_local_evaluation(
            local_evaluation, structural.load_record(proposal_path), proposal_path.resolve())
        self.assertEqual(evaluation['performance']['status'], 'not-measured')
        self.assertEqual(len(evaluation_sha), 64)
        with TemporaryDirectory() as temporary:
            observed = {}

            def generate(packet, _model):
                observed.update(packet)
                return {
                    'prior_prediction_assessment': 'inconclusive',
                    'outcome_reasoning': (
                        'The joint codegen prediction is reproduced, but load-only did not change '
                        'code and target performance remains unmeasured.'),
                    'mechanism': 'contiguous-memory',
                    'claim': 'The new factorial evidence isolates store demand as the active codegen term.',
                    'evidence_indices': [0, 1],
                    'falsification_conditions': [
                        'Matched store-only target and held-out tests fail to reproduce the decision or show a regression.'],
                    'known_limits': ['No target timing exists for this local factorial result.'],
                    'intervention': {
                        'kind': 'measurement-only',
                        'description': 'Evaluate the store-only contiguous beat candidate against complete V2 on a fresh admitted target workload.',
                        'scope': ['Keep the same V2 parent and all load costs at baseline.'],
                        'controls': ['Use stock GCC as primary reference and V2 as the immediate parent.'],
                    },
                    'prediction': {
                        'cost_records': ['VMAT_CONTIGUOUS store records only.'],
                        'vectorizer_decision': 'The local boundary should match store-only coefficient four.',
                        'code_generation': 'The V2 N8-N64 probe should select e32,mf2; other cases are unknown.',
                        'performance_direction': 'unknown',
                    },
                    'rationale': 'The factorial result isolates the store term; target performance is the missing discriminator.',
                    'research_classification': {
                        'novelty': 'refinement',
                        'mechanism_key': 'memory.contiguous.extra_physical_beat_cost',
                        'related_registry_ids': ['contiguous-extra-physical-beat-cost-20261207'],
                        'reason': 'Refines the prior contiguous proposal using the load/store factorial result.',
                    },
                }

            output = structural.propose(
                proposal_path, Path(temporary) / 'saturn-structural-proposals',
                generate=generate, supplemental_evidence_manifest=context_manifest,
                prior_local_evaluation_path=local_evaluation,
                research_registry_path=registry, integrated_model_path=model_path)
            record = structural.load_record(output)
            self.assertIsNone(record['parent_proposal_id'])
            self.assertEqual(record['parent_model_id'], 'saturn-comprehensive-v2-experimental')
            self.assertEqual(record['reasoning_history'][0]['action'],
                             'drafted a measurement-only cost-model proposal')
            self.assertIn('current evidence hashes:', record['reasoning_history'][0]['feedback'])
            self.assertIn('prior_evaluation', observed)
            self.assertEqual(observed['prior_evaluation']['evaluation_scope'],
                             'compiler-local-decision-and-QEMU-correctness-only')
            self.assertIn('do not claim the store-driven LMUL change is',
                          observed['iteration_learning_policy'])
            self.assertIn('complete_model_definition', observed['current_integrated_model'])

    def test_followup_accepts_stride176_selected_trip_and_distinct_roles(self):
        with TemporaryDirectory() as temp:
            prior_path = Path(temp) / 'prior.json'
            prior_path.write_text(SEED.read_text())
            result_path = Path(temp) / 'stride176-result.json'
            result_path.write_text(json.dumps(stride176_result()))
            packet_path = Path(temp) / 'evaluation.json'
            packet_path.write_text(json.dumps(stride176_packet(prior_path, result_path)))
            output = structural.propose(prior_path, Path(temp) / 'saturn-structural-proposals',
                lambda *_: followup_draft(), prior_evaluation_path=packet_path)
            self.assertEqual(structural.load_record(output)['parent_proposal_id'],
                             json.loads(prior_path.read_text())['proposal_id'])

    def test_stride176_rejects_wrong_trip_count(self):
        with TemporaryDirectory() as temp:
            prior_path = Path(temp) / 'prior.json'
            prior_path.write_text(SEED.read_text())
            result_path = Path(temp) / 'stride176-result.json'
            result_path.write_text(json.dumps(stride176_result()))
            packet = stride176_packet(prior_path, result_path)
            packet['cycles']['trip_count'] = 32
            packet_path = Path(temp) / 'evaluation.json'
            packet_path.write_text(json.dumps(packet))
            with self.assertRaisesRegex(ValueError, 'selected trip-count cycle protocol'):
                structural.propose(prior_path, Path(temp) / 'saturn-structural-proposals',
                    lambda *_: self.fail('model called'), prior_evaluation_path=packet_path)

    def test_stride176_rejects_failed_selected_role_status(self):
        with TemporaryDirectory() as temp:
            prior_path = Path(temp) / 'prior.json'
            prior_path.write_text(SEED.read_text())
            result = stride176_result()
            result['correctness_and_collection']['saturn_x1_status'] = 2
            result['correctness_and_collection']['saturn_x1_valid_rows'] = 33
            result_path = Path(temp) / 'stride176-result.json'
            result_path.write_text(json.dumps(result))
            packet_path = Path(temp) / 'evaluation.json'
            packet_path.write_text(json.dumps(stride176_packet(prior_path, result_path)))
            with self.assertRaisesRegex(ValueError, 'did not pass all correctness/output rows'):
                structural.propose(prior_path, Path(temp) / 'saturn-structural-proposals',
                    lambda *_: self.fail('model called'), prior_evaluation_path=packet_path)

    def test_stride176_rejects_failed_rocket_partial_rows(self):
        with TemporaryDirectory() as temp:
            prior_path = Path(temp) / 'prior.json'
            prior_path.write_text(SEED.read_text())
            result_path = Path(temp) / 'stride176-result.json'
            result_path.write_text(json.dumps(stride176_result()))
            packet = stride176_packet(prior_path, result_path)
            packet['cycles'].update(candidate_role='rocket', candidate_cycles=1)
            packet['codegen_delta']['candidate_elf_sha256'] = '9' * 64
            packet_path = Path(temp) / 'evaluation.json'
            packet_path.write_text(json.dumps(packet))
            with self.assertRaisesRegex(ValueError, 'incomplete or duplicate trip-count rows'):
                structural.propose(prior_path, Path(temp) / 'saturn-structural-proposals',
                    lambda *_: self.fail('model called'), prior_evaluation_path=packet_path)

    def test_stride176_rejects_aliased_role_elfs(self):
        with TemporaryDirectory() as temp:
            prior_path = Path(temp) / 'prior.json'
            prior_path.write_text(SEED.read_text())
            result = stride176_result()
            result['provenance']['elf_sha256']['x2'] = 'e' * 64
            result['provenance']['captured_stdout_sha256']['x2'] = 'b' * 64
            result['roles']['x2'] = {'status': 0, 'valid_rows': 35,
                                     'rows': result['roles']['scalar_and_x2_exact']['rows']}
            result_path = Path(temp) / 'stride176-result.json'
            result_path.write_text(json.dumps(result))
            packet = stride176_packet(prior_path, result_path)
            packet['cycles'].update(candidate_role='x2', candidate_cycles=39.006)
            packet['codegen_delta']['candidate_elf_sha256'] = 'e' * 64
            packet_path = Path(temp) / 'evaluation.json'
            packet_path.write_text(json.dumps(packet))
            with self.assertRaisesRegex(ValueError, 'aliased roles or identical ELF'):
                structural.propose(prior_path, Path(temp) / 'saturn-structural-proposals',
                    lambda *_: self.fail('model called'), prior_evaluation_path=packet_path)

    def test_stride176_rejects_tampered_summary(self):
        with TemporaryDirectory() as temp:
            prior_path = Path(temp) / 'prior.json'
            prior_path.write_text(SEED.read_text())
            result_path = Path(temp) / 'stride176-result.json'
            result_path.write_text(json.dumps(stride176_result()))
            packet = stride176_packet(prior_path, result_path)
            result_path.write_text(result_path.read_text() + ' ')
            packet_path = Path(temp) / 'evaluation.json'
            packet_path.write_text(json.dumps(packet))
            with self.assertRaisesRegex(ValueError, 'receipt content hash mismatch'):
                structural.propose(prior_path, Path(temp) / 'saturn-structural-proposals',
                    lambda *_: self.fail('model called'), prior_evaluation_path=packet_path)

    def test_stride176_rejects_malformed_counts_status_rows_and_output_hash(self):
        mutations = [
            ('bool exit status', lambda r: r['correctness_and_collection'].__setitem__('saturn_x1_status', True),
             'did not pass all correctness/output rows'),
            ('duplicate trip counts', lambda r: r['measurement'].__setitem__('trip_counts', [1, 2, 4, 8, 8]),
             'selected trip-count cycle protocol'),
            ('boolean row n', lambda r: r['roles']['saturn_x1']['rows'][0].__setitem__('n', True),
             'incomplete or duplicate trip-count rows'),
            ('extra row', lambda r: r['roles']['saturn_x1']['rows'].append(
                dict(r['roles']['saturn_x1']['rows'][0])), 'incomplete or duplicate trip-count rows'),
            ('bad stdout hash', lambda r: r['provenance']['captured_stdout_sha256'].__setitem__(
                'saturn_x1', 'not-a-digest'), 'ELF/output hash'),
            ('bad AGFI', lambda r: r['target'].__setitem__('agfi', 'not-an-agfi'),
             'workload, image, or run status'),
        ]
        for label, mutate, expected in mutations:
            with self.subTest(label=label), TemporaryDirectory() as temp:
                prior_path = Path(temp) / 'prior.json'
                prior_path.write_text(SEED.read_text())
                result = stride176_result()
                mutate(result)
                result_path = Path(temp) / 'stride176-result.json'
                result_path.write_text(json.dumps(result))
                packet_path = Path(temp) / 'evaluation.json'
                packet_path.write_text(json.dumps(stride176_packet(prior_path, result_path)))
                with self.assertRaisesRegex(ValueError, expected):
                    structural.propose(prior_path, Path(temp) / 'saturn-structural-proposals',
                        lambda *_: self.fail('model called'), prior_evaluation_path=packet_path)

    def test_stride176_requires_matching_driver_and_measurement_protocol(self):
        mutations = [
            ('calls_per_sample', lambda r: r['measurement'].__setitem__('calls_per_sample', 2048)),
            ('trials_per_trip_count', lambda r: (
                r['measurement'].__setitem__('trials_per_trip_count', 6),
                r['correctness_and_collection'].__setitem__('scalar_valid_rows', 30),
                r['correctness_and_collection'].__setitem__('saturn_x1_valid_rows', 30))),
            ('trip_counts', lambda r: (
                r['measurement'].__setitem__('trip_counts', [1, 2, 4, 8]),
                r['roles']['scalar_and_x2_exact'].__setitem__(
                    'rows', r['roles']['scalar_and_x2_exact']['rows'][:4]),
                r['roles']['saturn_x1'].__setitem__('rows', r['roles']['saturn_x1']['rows'][:4]),
                r['correctness_and_collection'].__setitem__('scalar_valid_rows', 28),
                r['correctness_and_collection'].__setitem__('saturn_x1_valid_rows', 28))),
            ('metric', lambda r: r['measurement'].__setitem__('metric', 'other scope')),
            ('repeat_scope', lambda r: r['measurement'].__setitem__('repeat_scope', 'other run scope')),
            ('driver_sha256', lambda r: r['target'].__setitem__('driver_sha256', '7' * 64)),
        ]
        for field, mutate in mutations:
            with self.subTest(field=field), TemporaryDirectory() as temp:
                prior_path = Path(temp) / 'prior.json'
                prior_path.write_text(SEED.read_text())
                candidate = stride176_result()
                baseline = stride176_result()
                mutate(baseline)
                candidate_path = Path(temp) / 'candidate-summary.json'
                baseline_path = Path(temp) / 'baseline-summary.json'
                candidate_path.write_text(json.dumps(candidate))
                baseline_path.write_text(json.dumps(baseline))
                packet = stride176_packet(prior_path, candidate_path)
                packet['cycles'].update(candidate_receipt_path=candidate_path.name,
                    baseline_receipt_path=baseline_path.name,
                    baseline_receipt_sha256=structural._sha256(baseline_path))
                packet_path = Path(temp) / 'evaluation.json'
                packet_path.write_text(json.dumps(packet))
                with self.assertRaisesRegex(ValueError, f'differ in {field}'):
                    structural.propose(prior_path, Path(temp) / 'saturn-structural-proposals',
                        lambda *_: self.fail('model called'), prior_evaluation_path=packet_path)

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

    def test_followup_accepts_generic_c_per_kernel_mode_rows(self):
        with TemporaryDirectory() as temp:
            prior_path = Path(temp) / 'prior.json'
            prior_path.write_text(SEED.read_text())
            packet = evaluation_packet(prior_path)
            generic = {
                'schema': 'saturn-generic-c-result-v1',
                'status': 'correct-clean-shutdown', 'clean_shutdown': True,
                'workload_id': 'integer-divrem-cost-sensitivity-v2',
                'image_id': 'accepted-image-v1', 'worker_id': 'worker-2',
                'timing_scope': 'microbenchmark target rdcycle; raw target cycles',
                'target_cycles': {},
                'variant_elf_sha256': {'candidate': 'f' * 64, 'baseline': 'e' * 64},
            }
            for role, raw_cycles in (('candidate', 120000), ('baseline', 160000)):
                generic['target_cycles'][role] = {
                    'trip_count': 8, 'post_oracle': True, 'timing_valid': True,
                    'counter_scale': {'status': 'pass'},
                    'mode_checksums': {'small': 'ab'},
                    'rows': [{'kernel': 'u32_div_single', 'mode': 'small',
                              'sample': sample, 'calls': 512,
                              'raw_cycles': raw_cycles}
                             for sample in range(5)],
                }
            result_path = Path(temp) / 'generic-kernel-result.json'
            result_path.write_text(json.dumps(generic))
            digest = structural._sha256(result_path)
            packet['cycles'].update(
                candidate_cycles=120000 / 512, baseline_cycles=160000 / 512,
                candidate_role='candidate', baseline_role='baseline',
                candidate_receipt_path=result_path.name,
                baseline_receipt_path=result_path.name,
                candidate_receipt_sha256=digest, baseline_receipt_sha256=digest,
                kernel='u32_div_single', mode='small', trip_count=8)
            packet['correctness'] = {'status': 'passed', 'oracle_checksum': 'ab'}
            evaluation_path = Path(temp) / 'evaluation.json'
            evaluation_path.write_text(json.dumps(packet))
            output = structural.propose(
                prior_path, Path(temp) / 'saturn-structural-proposals',
                lambda *_: followup_draft(), prior_evaluation_path=evaluation_path)
            self.assertEqual(structural.load_record(output)['parent_proposal_id'],
                             json.loads(prior_path.read_text())['proposal_id'])

    def test_generic_c_per_kernel_feedback_rejects_failed_scale_gate(self):
        with TemporaryDirectory() as temp:
            prior_path = Path(temp) / 'prior.json'
            prior_path.write_text(SEED.read_text())
            packet = evaluation_packet(prior_path)
            generic = {
                'schema': 'saturn-generic-c-result-v1',
                'status': 'correct-clean-shutdown', 'clean_shutdown': True,
                'workload_id': 'integer-divrem-cost-sensitivity-v2',
                'image_id': 'accepted-image-v1',
                'timing_scope': 'microbenchmark target rdcycle; raw target cycles',
                'target_cycles': {},
                'variant_elf_sha256': {'candidate': 'f' * 64, 'baseline': 'e' * 64},
            }
            for role, raw_cycles in (('candidate', 120000), ('baseline', 160000)):
                generic['target_cycles'][role] = {
                    'trip_count': 8, 'post_oracle': True, 'timing_valid': True,
                    'counter_scale': {'status': 'fail' if role == 'candidate' else 'pass'},
                    'rows': [{'kernel': 'u32_div_single', 'mode': 'small',
                              'sample': sample, 'calls': 512,
                              'raw_cycles': raw_cycles}
                             for sample in range(5)],
                }
            result_path = Path(temp) / 'generic-kernel-result.json'
            result_path.write_text(json.dumps(generic))
            digest = structural._sha256(result_path)
            packet['cycles'].update(
                candidate_cycles=120000 / 512, baseline_cycles=160000 / 512,
                candidate_role='candidate', baseline_role='baseline',
                candidate_receipt_path=result_path.name,
                baseline_receipt_path=result_path.name,
                candidate_receipt_sha256=digest, baseline_receipt_sha256=digest,
                kernel='u32_div_single', mode='small', trip_count=8)
            evaluation_path = Path(temp) / 'evaluation.json'
            evaluation_path.write_text(json.dumps(packet))
            with self.assertRaisesRegex(ValueError, 'valid repeated target rows'):
                structural.propose(
                    prior_path, Path(temp) / 'saturn-structural-proposals',
                    lambda *_: self.fail('model called'),
                    prior_evaluation_path=evaluation_path)

    def test_followup_accepts_hash_bound_reduction_cycle_v2_hardware_record(self):
        with TemporaryDirectory() as temp:
            prior_path = Path(temp) / 'prior.json'
            prior = json.loads(SEED.read_text())
            prior['intervention']['kind'] = 'measurement-only'
            prior['intervention']['patch_sha256'] = None
            prior_path.write_text(json.dumps(prior))
            packet = evaluation_packet(prior_path)
            result = {
                'schema': 'saturn-reduction-cycle-v2-hardware-results-v1',
                'status': 'exploratory-one-valid-worker-one-guest-panic',
                'contract': {'manifest_sha256': '1' * 64, 'n': 8,
                             'trials_per_kernel': 5,
                             'scalar_elf_sha256': 'e' * 64,
                             'saturn_elf_sha256': 'f' * 64},
                'platform': {'agfi': 'agfi-012e92467d7d2149a',
                             'driver_sha256': '2' * 64,
                             'vlen_bits': 256, 'dlen_bits': 128},
                'worker_outcomes': {'worker2': {
                    'outcome': 'correct-clean-shutdown', 'postflight_idle': True,
                    'guest_validation': 'adapter-valid; correctness passed; target rows collected',
                    'image_id': 'image-123'}},
                'measurements': {
                    'hardware_cycle_semantics_verified': False,
                    'performance_claim_allowed': False,
                    'kernels': {'reduce_sum': {
                        'scalar': {'raw_cycles': [99, 100, 101, 100, 99],
                                   'raw_median_range': [100, 99, 101]},
                        'saturn': {'raw_cycles': [199, 200, 201, 200, 199],
                                   'raw_median_range': [200, 199, 201]}}}},
            }
            result_path = Path(temp) / 'reduction-result.json'
            result_path.write_text(json.dumps(result))
            digest = structural._sha256(result_path)
            packet['cycles'].update(
                candidate_cycles=200, baseline_cycles=100,
                candidate_receipt_sha256=digest, baseline_receipt_sha256=digest,
                candidate_receipt_path=result_path.name,
                baseline_receipt_path=result_path.name,
                candidate_role='saturn', baseline_role='scalar', kernel='reduce_sum')
            packet['codegen_delta'].update(
                baseline_elf_sha256='e' * 64, candidate_elf_sha256='f' * 64,
                summary='Saturn emits a vector reduction; scalar control is a scalar loop.')
            packet_path = Path(temp) / 'evaluation.json'
            packet_path.write_text(json.dumps(packet))
            output = structural.propose(
                prior_path, Path(temp) / 'saturn-structural-proposals',
                lambda *_: followup_draft(), prior_evaluation_path=packet_path)
            self.assertEqual(structural.load_record(output)['parent_proposal_id'],
                             prior['proposal_id'])

    def test_reduction_feedback_rejects_nonmedian_or_failed_cycle_record(self):
        with TemporaryDirectory() as temp:
            prior_path = Path(temp) / 'prior.json'
            prior = json.loads(SEED.read_text())
            prior['intervention']['kind'] = 'measurement-only'
            prior['intervention']['patch_sha256'] = None
            prior_path.write_text(json.dumps(prior))
            result = {
                'schema': 'saturn-reduction-cycle-v2-hardware-results-v1',
                'status': 'exploratory-one-valid-worker-one-guest-panic',
                'contract': {'manifest_sha256': '1' * 64, 'n': 8,
                             'trials_per_kernel': 5,
                             'scalar_elf_sha256': 'e' * 64,
                             'saturn_elf_sha256': 'f' * 64},
                'platform': {'agfi': 'agfi-012e92467d7d2149a',
                             'driver_sha256': '2' * 64,
                             'vlen_bits': 256, 'dlen_bits': 128},
                'worker_outcomes': {'worker2': {
                    'outcome': 'correct-clean-shutdown', 'postflight_idle': True,
                    'guest_validation': 'adapter-valid; correctness passed; target rows collected',
                    'image_id': 'image-123'}},
                'measurements': {
                    'hardware_cycle_semantics_verified': False,
                    'performance_claim_allowed': False,
                    'kernels': {'reduce_sum': {
                        'scalar': {'raw_cycles': [99, 100, 101, 100, 99],
                                   'raw_median_range': [100, 99, 101]},
                        'saturn': {'raw_cycles': [199, 200, 201, 200, 199],
                                   'raw_median_range': [200, 199, 201]}}}},
            }
            result_path = Path(temp) / 'reduction-result.json'
            result_path.write_text(json.dumps(result))
            digest = structural._sha256(result_path)
            packet = evaluation_packet(prior_path)
            packet['cycles'].update(
                candidate_cycles=201, baseline_cycles=100,
                candidate_receipt_sha256=digest, baseline_receipt_sha256=digest,
                candidate_receipt_path=result_path.name,
                baseline_receipt_path=result_path.name,
                candidate_role='saturn', baseline_role='scalar', kernel='reduce_sum')
            packet['codegen_delta'].update(
                baseline_elf_sha256='e' * 64, candidate_elf_sha256='f' * 64)
            packet_path = Path(temp) / 'evaluation.json'
            packet_path.write_text(json.dumps(packet))
            with self.assertRaisesRegex(ValueError, 'five raw target samples'):
                structural.propose(
                    prior_path, Path(temp) / 'saturn-structural-proposals',
                    lambda *_: self.fail('model called'), prior_evaluation_path=packet_path)

    def test_followup_accepts_patchless_measurement_only_prior(self):
        with TemporaryDirectory() as temp:
            prior = json.loads(SEED.read_text())
            prior['intervention']['kind'] = 'measurement-only'
            prior['intervention']['patch_sha256'] = None
            prior_path = Path(temp) / 'measurement-prior.json'
            prior_path.write_text(json.dumps(prior))
            packet = evaluation_packet(prior_path)
            self.assertIsNone(packet['patch_sha256'])
            evaluation_path = Path(temp) / 'evaluation.json'
            evaluation_path.write_text(json.dumps(packet))
            called = []
            output = structural.propose(
                prior_path, Path(temp) / 'saturn-structural-proposals',
                lambda payload, _model: (called.append(payload) or followup_draft()),
                prior_evaluation_path=evaluation_path)
            self.assertEqual(len(called), 1)
            self.assertIn('prior_evaluation', called[0])
            self.assertEqual(structural.load_record(output)['parent_proposal_id'],
                             prior['proposal_id'])

    def test_measurement_only_prior_rejects_nonnull_patch_evaluation(self):
        with TemporaryDirectory() as temp:
            prior = json.loads(SEED.read_text())
            prior['intervention']['kind'] = 'measurement-only'
            prior['intervention']['patch_sha256'] = None
            prior_path = Path(temp) / 'measurement-prior.json'
            prior_path.write_text(json.dumps(prior))
            packet = evaluation_packet(prior_path)
            packet['patch_sha256'] = 'a' * 64
            evaluation_path = Path(temp) / 'evaluation.json'
            evaluation_path.write_text(json.dumps(packet))
            with self.assertRaisesRegex(ValueError, 'patch hash'):
                structural.propose(
                    prior_path, Path(temp) / 'saturn-structural-proposals',
                    lambda *_: self.fail('model called'),
                    prior_evaluation_path=evaluation_path)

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

    def test_integrated_profile_evidence_manifest_is_hash_bound_and_typed(self):
        manifest_path = (Path(__file__).parents[1] / 'hardware_review'
                         / 'characterization' / 'saturn-integrated-profile-followup-20261204'
                         / 'evidence-manifest-v3.json')
        evidence, artifacts, bindings = structural.load_supplemental_evidence(
            manifest_path.relative_to(structural._REPO_ROOT))
        self.assertLessEqual(len(evidence), 12)
        self.assertIn('cost-model', {item['kind'] for item in evidence})
        self.assertIn('hardware-result', {item['kind'] for item in evidence})
        self.assertEqual(len(artifacts), len(evidence))
        self.assertEqual(bindings['manifest_sha256'], structural._sha256(manifest_path))

    def test_records_numeric_intervention_without_mislabelling_it_structural(self):
        with TemporaryDirectory() as temp:
            proposal = draft()
            proposal['intervention']['kind'] = 'numeric'
            proposal['intervention']['parameters'] = [{
                'name': 'riscv-saturn-int-div-element-cost',
                'baseline': 3, 'candidate': 4,
                'justification': 'Test the measured short-trip divide boundary.',
            }]
            output = structural.propose(SEED, Path(temp) / 'saturn-structural-proposals',
                                        lambda *_: proposal)
            record = structural.load_record(output)
            self.assertEqual(record['intervention']['kind'], 'numeric')
            self.assertEqual(record['intervention']['parameters'],
                             proposal['intervention']['parameters'])
            self.assertIn('numeric cost-model proposal',
                          record['reasoning_history'][0]['action'])

    def test_numeric_intervention_requires_exact_parameter_delta(self):
        proposal = draft()
        proposal['intervention']['kind'] = 'numeric'
        with self.assertRaisesRegex(ValueError, 'exact parameter names'):
            structural._validate_draft(proposal, 5)

    def test_numeric_measurement_followup_binds_candidate_parameter_values(self):
        with TemporaryDirectory() as temp:
            prior = json.loads(SEED.read_text())
            prior['intervention'].update(
                kind='numeric', patch_sha256=None,
                parameters=[{'name': 'riscv-saturn-int-div-element-cost',
                             'baseline': 3, 'candidate': 4,
                             'justification': 'A bounded numeric trial value.'}])
            prior_path = Path(temp) / 'numeric-prior.json'
            prior_path.write_text(json.dumps(prior))
            packet = evaluation_packet(prior_path)
            packet['parameter_values'] = [
                {'name': 'riscv-saturn-int-div-element-cost', 'value': 4}]
            evaluation_path = Path(temp) / 'evaluation.json'
            evaluation_path.write_text(json.dumps(packet))
            output = structural.propose(
                prior_path, Path(temp) / 'saturn-structural-proposals',
                lambda *_: followup_draft(), prior_evaluation_path=evaluation_path)
            self.assertEqual(structural.load_record(output)['parent_proposal_id'],
                             prior['proposal_id'])

    def test_numeric_measurement_followup_rejects_wrong_parameter_value(self):
        with TemporaryDirectory() as temp:
            prior = json.loads(SEED.read_text())
            prior['intervention'].update(
                kind='numeric', patch_sha256=None,
                parameters=[{'name': 'riscv-saturn-int-div-element-cost',
                             'baseline': 3, 'candidate': 4,
                             'justification': 'A bounded numeric trial value.'}])
            prior_path = Path(temp) / 'numeric-prior.json'
            prior_path.write_text(json.dumps(prior))
            packet = evaluation_packet(prior_path)
            packet['parameter_values'] = [
                {'name': 'riscv-saturn-int-div-element-cost', 'value': 3}]
            evaluation_path = Path(temp) / 'evaluation.json'
            evaluation_path.write_text(json.dumps(packet))
            with self.assertRaisesRegex(ValueError, 'parameter values differ'):
                structural.propose(
                    prior_path, Path(temp) / 'saturn-structural-proposals',
                    lambda *_: self.fail('model called'),
                    prior_evaluation_path=evaluation_path)

    def test_accepts_measurement_only_intervention_kind(self):
        proposal = draft()
        proposal['intervention']['kind'] = 'measurement-only'
        self.assertEqual(structural._validate_draft(proposal, 5)['intervention']['kind'],
                         'measurement-only')

    def test_direct_strided_is_distinct_from_indexed_memory_mechanism(self):
        proposal = draft()
        proposal['mechanism'] = 'direct-strided-memory'
        self.assertEqual(structural._validate_draft(proposal, 5)['mechanism'],
                         'direct-strided-memory')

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
        with self.assertRaisesRegex(ValueError, 'kind, description, scope, and controls'):
            structural._validate_draft(invalid, 5)
        invalid = draft()
        invalid['intervention']['kind'] = 'calibration-ish'
        with self.assertRaisesRegex(ValueError, 'intervention kind must be'):
            structural._validate_draft(invalid, 5)

    def test_hash_bound_registry_is_supplied_and_persisted(self):
        supplemental = Path(
            'examples/rocket_cost_model/hardware_review/characterization/'
            'int-divrem-v1/proposal-evidence.json')
        registry = Path(
            'examples/rocket_cost_model/hardware_review/characterization/'
            'saturn-research-registry-v1.json')
        with TemporaryDirectory() as temp:
            output = Path(temp) / 'saturn-structural-proposals'
            observed = {}

            def generate(packet, _model):
                observed.update(packet)
                return {
                    **draft(),
                    'evidence_indices': [0],
                    'research_classification': {
                        'novelty': 'new',
                        'mechanism_key': 'data_movement.register_gather_selector',
                        'related_registry_ids': [],
                        'reason': 'This selector lowering is not represented in the current registry.',
                    },
                }

            path = structural.propose(
                SEED, output, generate=generate,
                supplemental_evidence_manifest=supplemental,
                research_registry_path=registry)
            record = structural.load_record(path)
            self.assertIn('research_registry', observed)
            expected_hash = structural._sha256(
                structural._repo_characterization_file(registry.as_posix(), 'registry')[0])
            feedback = record['reasoning_history'][0]['feedback']
            self.assertIn(expected_hash, feedback)
            self.assertEqual(record['research_registry_assessment']['novelty'], 'new')
            self.assertEqual(record['research_registry_assessment']['mechanism_key'],
                             'data_movement.register_gather_selector')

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
        self.assertIn('repeatable code-generation or target-result contrast',
                      selected[0]['system_message'])
        self.assertIn('performance_direction value must be exactly',
                      selected[0]['system_message'])
        self.assertIn('list each parameter name exactly once',
                      selected[0]['system_message'])
        self.assertIn('Never map target cycles directly to GCC cost units',
                      selected[0]['system_message'])
        self.assertEqual(prompt_calls, [{'tools': []}])

    def test_hash_bound_registry_is_supplied_and_persisted(self):
        supplemental = Path(
            'examples/rocket_cost_model/hardware_review/characterization/'
            'int-divrem-v1/proposal-evidence.json')
        registry = Path(
            'examples/rocket_cost_model/hardware_review/characterization/'
            'saturn-research-registry-v1.json')
        with TemporaryDirectory() as temp:
            output = Path(temp) / 'saturn-structural-proposals'
            observed = {}

            def generate(packet, _model):
                observed.update(packet)
                return {
                    **draft(),
                    'evidence_indices': [0],
                    'research_classification': {
                        'novelty': 'new',
                        'mechanism_key': 'data_movement.register_gather_selector',
                        'related_registry_ids': [],
                        'reason': 'This selector lowering is not represented in the current registry.',
                    },
                }

            path = structural.propose(
                SEED, output, generate=generate,
                supplemental_evidence_manifest=supplemental,
                research_registry_path=registry)
            record = structural.load_record(path)
            self.assertIn('research_registry', observed)
            expected_hash = structural._sha256(
                structural._repo_characterization_file(registry.as_posix(), 'registry')[0])
            feedback = record['reasoning_history'][0]['feedback']
            self.assertIn(expected_hash, feedback)
            self.assertEqual(record['research_registry_assessment']['novelty'], 'new')
            self.assertEqual(record['research_registry_assessment']['mechanism_key'],
                             'data_movement.register_gather_selector')

    def test_registry_duplicate_preserves_rejected_draft_without_accepting_it(self):
        supplemental = Path(
            'examples/rocket_cost_model/hardware_review/characterization/'
            'int-divrem-v1/proposal-evidence.json')
        registry = Path(
            'examples/rocket_cost_model/hardware_review/characterization/'
            'saturn-research-registry-v1.json')
        with TemporaryDirectory() as temp:
            output = Path(temp) / 'saturn-structural-proposals'

            def duplicate(packet, _model):
                return {
                    **draft(),
                    'evidence_indices': [0],
                    'research_classification': {
                        'novelty': 'new',
                        'mechanism_key': 'memory.direct_strided.global_request_cost',
                        'related_registry_ids': [],
                        'reason': 'This claim is worded differently from previous work.',
                    },
                }

            with self.assertRaisesRegex(ValueError, 'existing mechanism as new'):
                structural.propose(
                    SEED, output, generate=duplicate,
                    supplemental_evidence_manifest=supplemental,
                    research_registry_path=registry)
            rejected = list(output.glob('rejected-draft-*.json'))
            self.assertEqual(len(rejected), 1)
            record = json.loads(rejected[0].read_text())
            self.assertEqual(record['status'], 'rejected-by-proposal-validator')
            self.assertIn('existing mechanism as new', record['validation_error'])
            self.assertEqual(record['draft']['research_classification']['novelty'], 'new')
            self.assertEqual(record['draft']['evidence_indices'], [0])
            self.assertEqual(rejected[0].stat().st_mode & 0o777, 0o600)
            self.assertEqual(output.stat().st_mode & 0o777, 0o700)
            self.assertEqual(list(output.glob('saturn-proposal-*.json')), [])


if __name__ == '__main__':
    unittest.main()
