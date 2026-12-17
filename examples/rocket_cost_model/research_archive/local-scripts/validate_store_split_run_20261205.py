from pathlib import Path
import json
from examples.rocket_cost_model.microbench.generic_c_lane_v1 import adapter
stage = Path('/home/ubuntu/cs262_compiler/saturn-spec-lane/staging/tsvc-s2102-store-split-v1-worker1-sample001-fd9ee87a6')
plan = adapter.verify_stage(stage)
identity = plan['identity']
image = json.loads((stage / 'image-receipt.json').read_text())
completion = json.loads((stage / 'runworkload-completion.json').read_text())
post = json.loads((stage / 'postrun-preflight.json').read_text())
run = Path('/home/ubuntu/cs262_compiler/saturn-spec-lane/worker1-pinned-isolated-20261202/sims/firesim/deploy/results-workload/2026-12-05--16-49-20-saturn-generic-c-4106e61a876b4a8b21dba40c-4106e61a876b4a8b/saturn-generic-c-4106e61a876b4a8b21dba40c0')
uart = (run / 'uartlog').read_text(errors='replace')
manifest = adapter.fixed_manifest(identity['workload_id'])
guest = adapter.validate_guest_result(run / 'result', identity)
# The fixed original-TSVC runner captures inherited stderr per role but does not
# relay it into UART. Validate those exact markers in their recorded channel.
role_progress = {}
for name in manifest['variants']:
    lines = [line.strip() for line in (run / 'result/variants' / (name + '.stderr')).read_text(errors='replace').splitlines() if line.startswith('TSVC_ORIGINAL_PROGRESS|')]
    expected = [f'TSVC_ORIGINAL_PROGRESS|role={name}|kernel=s2102|phase={phase}' for phase in ('main-entry', 'init-complete', 'kernel-start', 'kernel-complete', 'oracle-pass', 'main-complete')]
    if lines != expected:
        raise ValueError(f'guest stderr progress sequence mismatch for {name}')
    role_progress[name] = lines
parser_view = []
for line in uart.splitlines():
    parser_view.append(line)
    stripped = line.strip()
    if stripped.startswith('SATURN_ROLE_BEGIN|'):
        name = stripped.split('|', 2)[1]
        parser_view.extend(role_progress[name])
progress = adapter.validate_guest_progress_markers('\n'.join(parser_view) + '\n', identity, manifest)
assert completion.get('returncode') == 0
assert post['worker']['idle'] is True
assert 'reboot: Power down' in uart
results = guest['guest_results']
assert len({record['output_hash'] for record in results.values()}) == 1
summary = {
    'workload_id': identity['workload_id'], 'sample': identity['sample'],
    'image_id': plan['image_id'], 'manifest_sha256': identity['manifest_sha256'],
    'elf_sha256': {name: variant['elf_sha256'] for name, variant in manifest['variants'].items()},
    'completion_rc': completion['returncode'],
    'correctness': {'all_roles_pass': True, 'output_hash': next(iter(results.values()))['output_hash'],
                    'progress_channel': 'per-role guest stderr; exact ordered sequence validated separately from UART'},
    'target_cycles': {'validity': 'exploratory; no scaling/repetition qualification',
                      'roles': {name: {'cycles': result['cycles'], 'output_hash': result['output_hash'],
                                       'mismatches': result['mismatches']}
                                for name, result in results.items()}},
    'raw_uart_sha256': adapter.sha256(run / 'uartlog'),
    'clean_shutdown': True,
    'postflight': {'idle': post['worker']['idle'], 'free_bytes': post['worker']['free_bytes'],
                   'sha256': adapter.sha256(stage / 'postrun-preflight.json')},
    'progress_parser_status': progress['runner_entered'],
}
print(json.dumps(summary, sort_keys=True))
