"""Intake/staging unit fixtures are not SPEC programs or performance tests."""

import json
from pathlib import Path
import subprocess

import pytest
import yaml

from examples.rocket_cost_model.saturn_spec import bundle as b, staging as s, results as r
from examples.rocket_cost_model.spec_vector_baseline import role_settings


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2) + '\n')


def riscv64_static_elf_fixture():
    """Minimal ELF header for testing launcher admission, never executed."""
    header = bytearray(64)
    header[:7] = b'\x7fELF\x02\x01\x01'
    header[16:18] = (2).to_bytes(2, 'little')
    header[18:20] = (243).to_bytes(2, 'little')
    header[20:24] = (1).to_bytes(4, 'little')
    header[32:40] = (64).to_bytes(8, 'little')
    header[52:54] = (64).to_bytes(2, 'little')
    header[54:56] = (56).to_bytes(2, 'little')
    header[56:58] = (1).to_bytes(2, 'little')
    load_segment = bytearray(56)
    load_segment[:4] = (1).to_bytes(4, 'little')  # PT_LOAD, no PT_INTERP
    return bytes(header + load_segment)


@pytest.fixture
def incoming(tmp_path, monkeypatch):
    root = tmp_path / 'incoming'
    for name, data in {'payload/program': b'ELF unit fixture, never executed',
                       'payload/input.dat': b'input fixture\n', 'reference/s.txt': b'answer fixture\n',
                       'metadata/validation.log': b' Success 648.exchange2_s base test fixture\n'}.items():
        p = root / name; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(data)
    monkeypatch.setattr(b, 'EXCHANGE2_BASELINES', {'1-scalar': b.sha(root / 'payload/program'), '2-generic-vector': b.sha(root / 'payload/program')})
    monkeypatch.setattr(b, 'EXCHANGE2_REFERENCE_SHA', b.sha(root / 'reference/s.txt'))
    monkeypatch.setattr(b, 'EXCHANGE2_REFERENCE_BYTES', (root / 'reference/s.txt').stat().st_size)
    monkeypatch.setattr(b, 'BASELINE_GCC_SHA', 'a' * 64)
    compiler = {'gcc_version': '15.1.0', 'gcc_revision': b.GCC_REVISION,
                'role': '2-generic-vector', 'target_flags': role_settings('2-generic-vector')[1],
                'compiler_sha256': 'a' * 64, 'snapshot_id': 'b' * 64, 'candidate_id': None}
    isa = {'elf_sha256': b.sha(root / 'payload/program'), 'abi': 'lp64d', 'linkage': 'static',
           'vlen_bits': 256, 'dlen_bits': 128,
           'riscv_arch': 'rv64i2p1_m2p0_a2p1_f2p2_d2p2_c2p0_v1p0_zvbb1p0_zvl128b1p0',
           'static_rvv_instruction_count': 4}
    write(root / 'metadata/compiler.json', compiler); write(root / 'metadata/isa.json', isa)
    m = {'schema_version': 1, 'role': '2-generic-vector', 'candidate_id': None,
         'benchmark': '648.exchange2_s', 'input_id': 'test-input-1', 'size': 'test',
         'source_variant': b.SOURCE, 'target': b.TARGET.copy(), 'executable': 'payload/program',
         'compiler_manifest': 'metadata/compiler.json', 'isa_metadata': 'metadata/isa.json',
         'validation_manifest': 'metadata/validation.json', 'inputs': {'input.dat': 'payload/input.dat'},
         'expected_outputs': {'s.txt': 'reference/s.txt'},
         'argv': ['./program', 'input.dat', "quoted';not-shell"], 'stdin': None,
         'stdout': 'stdout.txt', 'stderr': 'stderr.txt'}
    validation = {'status': 'passed', 'spec_validation': 'passed', 'backend': 'qemu',
        **{k: m[k] for k in ['role', 'benchmark', 'size', 'input_id', 'source_variant']},
        'target_vlen': 256, 'target_dlen': 128, 'elf_sha256': isa['elf_sha256'],
        'compiler_manifest_sha256': b.sha(root / m['compiler_manifest']),
        'isa_metadata_sha256': b.sha(root / m['isa_metadata']),
        'inputs_sha256': {k: b.sha(root / p) for k, p in m['inputs'].items()},
        'expected_outputs_sha256': {k: b.sha(root / p) for k, p in m['expected_outputs'].items()},
        'invocation_sha256': b.canonical({k: m[k] for k in ('argv', 'stdin', 'stdout', 'stderr')}),
        'validation_log': 'metadata/validation.log'}
    write(root / m['validation_manifest'], validation)
    m['files_sha256'] = {p.relative_to(root).as_posix(): b.sha(p) for p in root.rglob('*') if p.is_file()}
    write(root / 'manifest.json', m)
    monkeypatch.setattr(b, 'inspect_elf', lambda *args: {k: isa[k] for k in ('riscv_arch', 'static_rvv_instruction_count')})
    return root, m


def verify(root):
    return b.verify(root, b.sha(root / 'manifest.json'), 'readelf-not-executed', 'objdump-not-executed')


def test_full_intake_and_no_overwrite(incoming, tmp_path):
    root, m = incoming
    snapshot = b.intake(root, tmp_path / 'verified', b.sha(root / 'manifest.json'), 'readelf', 'objdump')
    assert verify(snapshot / 'bundle') == m
    with pytest.raises(FileExistsError):
        b.intake(root, tmp_path / 'verified', b.sha(root / 'manifest.json'), 'readelf', 'objdump')


@pytest.mark.parametrize('change', ['file_hash', 'missing_hash', 'extra_file', 'symlink', 'escape',
    'target_scalar', 'vlen128', 'GCC13', 'wrong_flags', 'wrong_isa', 'validation_vlen128',
    'validation_failed', 'stale_input', 'missing_expected', 'shell_executable', 'path_collision'])
def test_reject_invalid_bundle(incoming, change):
    root, m = incoming
    if change == 'file_hash': (root / 'payload/input.dat').write_bytes(b'changed')
    elif change == 'missing_hash': del m['files_sha256']['payload/input.dat']
    elif change == 'extra_file': (root / 'unlisted').write_bytes(b'extra')
    elif change == 'symlink': (root / 'payload/input.dat').unlink(); (root / 'payload/input.dat').symlink_to(root / 'payload/program')
    elif change == 'escape': m['inputs'] = {'../escape': 'payload/input.dat'}
    elif change == 'target_scalar': m['target']['agfi'] = 'agfi-033a86c6e5d006fc8'
    elif change == 'vlen128': m['target']['vlen_bits'] = 128
    elif change in ('GCC13', 'wrong_flags'):
        path = root / m['compiler_manifest']; d = b.read_json(path)
        d['gcc_version' if change == 'GCC13' else 'target_flags'] = '13.2.0' if change == 'GCC13' else '-O0'
        write(path, d); m['files_sha256'][m['compiler_manifest']] = b.sha(path)
    elif change == 'wrong_isa':
        path = root / m['isa_metadata']; d = b.read_json(path); d['riscv_arch'] += '_zvl512b1p0'
        write(path, d); m['files_sha256'][m['isa_metadata']] = b.sha(path)
    elif change in ('validation_vlen128', 'validation_failed', 'stale_input'):
        path = root / m['validation_manifest']; d = b.read_json(path)
        if change == 'validation_vlen128': d['target_vlen'] = 128
        elif change == 'validation_failed': d['status'] = 'failed'
        else: d['inputs_sha256'] = {'input.dat': 'c' * 64}
        write(path, d); m['files_sha256'][m['validation_manifest']] = b.sha(path)
    elif change == 'missing_expected': m['expected_outputs'] = {}
    elif change == 'shell_executable': m['argv'][0] = '/bin/sh'
    elif change == 'path_collision': m['stdout'] = 'program'
    write(root / 'manifest.json', m)
    with pytest.raises(ValueError): verify(root)


def test_require_external_manifest_hash_and_unique_json(incoming):
    root, _ = incoming
    with pytest.raises(ValueError): b.verify(root, 'd' * 64, 'readelf', 'objdump')
    (root / 'manifest.json').write_text('{"schema_version":1,"schema_version":1}')
    with pytest.raises(ValueError): verify(root)


def test_recheck_snapshot_after_copy(incoming, tmp_path, monkeypatch):
    root, _ = incoming
    original = b.shutil.copytree
    def changing_copy(src, dest, *args, **kw):
        result = original(src, dest, *args, **kw)
        if Path(src) == root:
            (Path(dest) / 'payload/input.dat').write_bytes(b'changed during copy')
        return result
    monkeypatch.setattr(b.shutil, 'copytree', changing_copy)
    key = b.sha(root / 'manifest.json')
    with pytest.raises(ValueError): b.intake(root, tmp_path / 'verified', key, 'r', 'o')
    assert (tmp_path / 'verified' / key / 'REJECTED').exists()


@pytest.fixture
def staged(incoming, tmp_path, monkeypatch):
    root, _ = incoming
    artifact = tmp_path / 'artifacts'; artifact.mkdir()
    probe = artifact / 'probe'; probe.write_bytes(b'reused accepted probe fixture')
    bundle = artifact / 'driver.tar.gz'; bundle.write_bytes(b'accepted bundle fixture')
    runtime = artifact / 'runtime.yaml'
    runtime.write_text(yaml.safe_dump({'run_farm': {}, 'metasimulation': {}, 'target_config': {}, 'workload': {}}))
    adapter = artifact / 'native-manager.py'
    adapter.write_text("from pathlib import Path\n"
                       "root=Path('/home/ubuntu/cs262_compiler/chipyard-saturn-19a07f6/sims/firesim/deploy')\n"
                       "runtime='config_runtime_saturn_gate.yaml'\nhwdb='config_hwdb.yaml'\n"
                       "system_known_hosts='/home/ubuntu/.ssh/known_hosts'\n")
    platform = tmp_path / 'platform.json'
    site = {'chipyard_root': str(tmp_path / 'chipyard'), 'worker_id': 'unit-worker', 'worker_ip': '127.0.0.1',
            'ssh_key': '/unit/key', 'known_hosts': '/unit/known_hosts',
            'readelf': 'not-executed', 'objdump': 'not-executed', 'artifacts': {
                k: {'path': str(p), 'sha256': b.sha(p)} for k, p in {
                    'rvv_probe': probe, 'native_manager_adapter': adapter, 'driver_bundle': bundle,
                    'runtime_template': runtime, 'base_bootbinary': probe, 'base_rootfs': probe}.items()}}
    write(platform, site)
    monkeypatch.setattr(s, 'verify_platform', lambda path, **_kwargs: site)
    snapshot = b.intake(root, tmp_path / 'verified', b.sha(root / 'manifest.json'), 'r', 'o')
    out = tmp_path / 'staging'
    plan = s.stage(snapshot, platform, out, 'baseline', 0)
    return out, plan, site


def test_stage_only_and_hashes(staged):
    out, p, _ = staged
    assert s.verify_stage(out) == p
    assert p['state'] == 'staged_only_not_constructed'
    assert not list(out.rglob('*.img'))
    assert yaml.safe_load((out / 'config_runtime.yaml').read_text())['metasimulation']['metasimulation_enabled'] is False
    hwdb = yaml.safe_load((out / 'config_hwdb.yaml').read_text())
    assert next(iter(hwdb.values()))['driver_tar'].startswith('file://')
    native = (out / 'native-manager-staged.py').read_text()
    assert "root = Path(" + repr(str((Path(p['platform']).parent / 'chipyard' / 'sims/firesim').resolve())) + ") / 'deploy'" in native
    subprocess.run(['sh', '-n', str(out / 'overlay/root/saturn-spec/run.sh')], check=True)


def test_cycle_stage_binds_static_wrapper_and_invocation(staged, tmp_path):
    out, plan, _ = staged
    helper = tmp_path / 'cycle-exec'
    helper.write_bytes(riscv64_static_elf_fixture())
    candidate = tmp_path / 'cycle-stage'
    staged_plan = s.stage(plan['snapshot'], plan['platform'], candidate, 'search', 1,
                          cycle_wrapper=helper)
    identity = staged_plan['identity']
    assert identity['protocol'] == s.CYCLE_PROTOCOL
    assert identity['cycle_wrapper_sha256'] == b.sha(helper)
    assert b.sha(candidate / 'overlay/root/saturn-spec/cycle-exec') == b.sha(helper)
    script = (candidate / 'overlay/root/saturn-spec/run.sh').read_text()
    assert '/root/saturn-spec/cycle-exec /root/saturn-spec/result/cycles.txt -- ./program' in script
    assert s.verify_stage(candidate) == staged_plan
    assert b.sha(out / 'overlay/root/saturn-spec/bundle/payload/program') == \
           b.sha(candidate / 'overlay/root/saturn-spec/bundle/payload/program')


@pytest.mark.parametrize('file', ['overlay/root/saturn-spec/run.sh', 'overlay/root/saturn-spec/bundle/payload/input.dat',
                                 'config_runtime.yaml', 'config_hwdb.yaml', 'native-manager-staged.py'])
def test_reject_stale_stage(staged, file):
    out, _, _ = staged
    with (out / file).open('ab') as f: f.write(b'changed')
    with pytest.raises(ValueError): s.verify_stage(out)


def test_read_image_rejects_old_overlay(staged, tmp_path, monkeypatch):
    out, _, site = staged
    image = tmp_path / 'existing.img'; image.write_bytes(b'unit fixture, not a guest image')
    def debugfs(*args, **kwargs):
        return subprocess.CompletedProcess(args, 0)  # missing requested file, like an old image
    monkeypatch.setattr(s.subprocess, 'run', debugfs)
    with pytest.raises(ValueError): s.verify_image(out, image, site['artifacts']['base_bootbinary']['path'])


@pytest.fixture
def collected(staged, tmp_path):
    out, p, site = staged
    root = tmp_path / 'collected'; result = root / 'result'; result.mkdir(parents=True)
    data = {'job.status': '0', 'collection.status': '0', 'identity.json': json.dumps(p['identity']),
            'cpuinfo.txt': 'processor : 0\nisa : rv64imafdcv_zicsr\n',
            'probe.txt': 'RVV_GATE_VLEN_BITS=256\nRVV_GATE_FULL=0 RVV_GATE_TAIL=0\nRVV_GATE_CYCLE_BEFORE=100\nRVV_GATE_CYCLE_AFTER=200\nRVV_GATE_PASS\n',
            'probe.sha256': p['overlay_sha256']['root/saturn-spec/rvv-probe'] + '  probe\n',
            'executable.sha256': b.sha(out / 'overlay/root/saturn-spec/bundle/payload/program') + '  program\n',
            'time.txt': 'real 1.25\nuser 1.00\nsys 0.25\n', 'outputs/stdout.txt': 'answer fixture\n',
            'outputs/stderr.txt': '', 'outputs/s.txt': 'answer fixture\n'}
    for name, text in data.items():
        f = result / name; f.parent.mkdir(parents=True, exist_ok=True); f.write_text(text)
    (root / 'uartlog').write_text('reboot: Power down\n*** PASSED *** after 1000 cycles\n')
    image_file = tmp_path / 'rootfs'; image_file.write_bytes(b'image fixture')
    boot = Path(site['artifacts']['base_bootbinary']['path'])
    image = tmp_path / 'image.json'
    write(image, {'image_id': p['image_id'], 'plan_sha256': b.sha(out / 'plan.json'),
        'runtime_sha256': p['runtime_sha256'], 'rootfs': str(image_file), 'rootfs_sha256': b.sha(image_file),
        'bootbinary': str(boot), 'bootbinary_sha256': b.sha(boot)})
    preflight = tmp_path / 'preflight.json'
    write(preflight, {'checked_at': 1000, 'platform_sha256': p['identity']['platform_sha256'],
                     'worker': {'idle': True, 'instance_id': 'unit-worker', 'agfi': b.AGFI, 'driver_sha256': b.DRIVER_SHA}})
    completion = tmp_path / 'completion.json'
    write(completion, {'backend': 'fpga', 'task': 'runworkload', 'returncode': 0, 'image_id': p['image_id'],
        'worker_id': 'unit-worker', 'worker_lease_held': True, 'agfi': b.AGFI, 'driver_sha256': b.DRIVER_SHA,
        'vlen_bits': 256, 'phase': 'baseline', 'sample': 0, 'started_at': 1001, 'finished_at': 1002,
        'plan_sha256': b.sha(out / 'plan.json'), 'image_receipt_sha256': b.sha(image), 'preflight_sha256': b.sha(preflight)})
    return out, image, completion, preflight, root, tmp_path / 'result'


def test_collect_bound_correct_outputs(collected):
    assert r.collect(*collected)['target_guest_elapsed_seconds'] == 1.25


def test_parse_target_cycle_record():
    record = ('schema=1\ncounter=rdcycle\n'
              'scope=single-hart elapsed cycles from pre-exec to post-waitpid\n'
              'start=1000\nend=1125\ndelta=125\ncommand_status=0\n')
    parsed = r.parse_cycle_record(record, 0)
    assert parsed['delta'] == 125
    assert parsed['scope'] == 'single-hart elapsed cycles from pre-exec to post-waitpid'


def test_parse_ordered_target_cycle_record_v2():
    record = ('schema=2\ncounter=rdcycle\nordering=fence-iorw-memory-clobber\n'
              'scope=single-hart elapsed cycles from ordered pre-exec to ordered post-waitpid\n'
              'start=1000\nend=1250\ndelta=250\ncommand_status=0\n')
    parsed = r.parse_cycle_record(record, 0, s.CYCLE_PROTOCOL)
    assert parsed['delta'] == 250
    assert parsed['scope'] == 'single-hart elapsed cycles from ordered pre-exec to ordered post-waitpid'


@pytest.mark.parametrize('record', [
    ('schema=2\ncounter=rdcycle\n'
     'scope=single-hart elapsed cycles from ordered pre-exec to ordered post-waitpid\n'
     'start=1000\nend=1250\ndelta=250\ncommand_status=0\n'),
    ('schema=2\ncounter=rdcycle\nordering=fence-iorw-memory-clobber\n'
     'scope=single-hart elapsed cycles from pre-exec to post-waitpid\n'
     'start=1000\nend=1250\ndelta=250\ncommand_status=0\n'),
])
def test_reject_unordered_or_malformed_v2_cycle_record(record):
    with pytest.raises(ValueError):
        r.parse_cycle_record(record, 0, s.CYCLE_PROTOCOL)


@pytest.mark.parametrize('record,status', [
    ('', 0),
    ('schema=1\ncounter=rdcycle\nscope=single-hart elapsed cycles from pre-exec to post-waitpid\n'
     'start=1000\nend=1125\ndelta=124\ncommand_status=0\n', 0),
    ('schema=1\ncounter=rdcycle\nscope=single-hart elapsed cycles from pre-exec to post-waitpid\n'
     'start=1000\nend=1125\ndelta=125\ncommand_status=1\n', 0),
])
def test_reject_invalid_target_cycle_record(record, status):
    with pytest.raises(ValueError):
        r.parse_cycle_record(record, status)


def test_collect_separates_invocation_cycles_from_whole_boot(staged, tmp_path):
    _, base_plan, site = staged
    helper = tmp_path / 'cycle-exec'
    helper.write_bytes(riscv64_static_elf_fixture())
    out = tmp_path / 'cycle-stage'
    plan = s.stage(base_plan['snapshot'], base_plan['platform'], out, 'search', 1,
                   cycle_wrapper=helper)
    result = tmp_path / 'collected' / 'result'
    result.mkdir(parents=True)
    bundle = out / 'overlay/root/saturn-spec/bundle'
    result_files = {
        'job.status': '0\n', 'collection.status': '0\n',
        'identity.json': json.dumps(plan['identity']),
        'cpuinfo.txt': 'processor : 0\nisa : rv64imafdcv_zicsr\n',
        'probe.txt': ('RVV_GATE_VLEN_BITS=256\nRVV_GATE_FULL=0 RVV_GATE_TAIL=0\n'
                      'RVV_GATE_CYCLE_BEFORE=100\nRVV_GATE_CYCLE_AFTER=200\nRVV_GATE_PASS\n'),
        'probe.sha256': b.sha(out / 'overlay/root/saturn-spec/rvv-probe') + '  probe\n',
        'executable.sha256': b.sha(bundle / 'payload/program') + '  program\n',
        'time.txt': 'real 1.25\nuser 1.00\nsys 0.25\n',
        'cycles.txt': ('schema=2\ncounter=rdcycle\nordering=fence-iorw-memory-clobber\n'
                       'scope=single-hart elapsed cycles from ordered pre-exec to ordered post-waitpid\n'
                       'start=1000\nend=2250\ndelta=1250\ncommand_status=0\n'),
        'outputs/stdout.txt': 'answer fixture\n', 'outputs/stderr.txt': '',
        'outputs/s.txt': 'answer fixture\n',
    }
    for name, value in result_files.items():
        path = result / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(value)
    collected_root = result.parent
    (collected_root / 'uartlog').write_text('reboot: Power down\n*** PASSED *** after 1000 cycles\n')
    image_blob = tmp_path / 'rootfs'; image_blob.write_bytes(b'image fixture')
    boot = Path(site['artifacts']['base_bootbinary']['path'])
    image = tmp_path / 'image.json'
    write(image, {'image_id': plan['image_id'], 'plan_sha256': b.sha(out / 'plan.json'),
        'runtime_sha256': plan['runtime_sha256'], 'rootfs': str(image_blob),
        'rootfs_sha256': b.sha(image_blob), 'bootbinary': str(boot), 'bootbinary_sha256': b.sha(boot)})
    preflight = tmp_path / 'preflight.json'
    write(preflight, {'checked_at': 1000, 'platform_sha256': plan['identity']['platform_sha256'],
        'worker': {'idle': True, 'instance_id': 'unit-worker', 'agfi': b.AGFI, 'driver_sha256': b.DRIVER_SHA}})
    completion = tmp_path / 'completion.json'
    write(completion, {'backend': 'fpga', 'task': 'runworkload', 'returncode': 0,
        'image_id': plan['image_id'], 'worker_id': 'unit-worker', 'worker_lease_held': True,
        'agfi': b.AGFI, 'driver_sha256': b.DRIVER_SHA, 'vlen_bits': 256,
        'phase': 'search', 'sample': 1, 'started_at': 1001, 'finished_at': 1002,
        'plan_sha256': b.sha(out / 'plan.json'), 'image_receipt_sha256': b.sha(image),
        'preflight_sha256': b.sha(preflight)})
    receipt = r.collect(out, image, completion, preflight, collected_root, tmp_path / 'receipt')
    assert receipt['workload_invocation_target_cycles'] == 1250
    assert receipt['whole_boot_simulation_cycles'] == 1000


@pytest.mark.parametrize('change', ['wrong_output', 'vlen', 'stale_identity', 'no_shutdown', 'zero_time',
                                   'failed_job', 'failed_collection', 'manager', 'driver', 'phase', 'lease', 'expired'])
def test_reject_unusable_result(collected, change):
    out, image, completion, preflight, root, dest = collected
    paths = {'wrong_output': ('outputs/s.txt', 'wrong'), 'vlen': ('probe.txt', 'RVV_GATE_VLEN_BITS=128\n'),
             'stale_identity': ('identity.json', '{}'), 'zero_time': ('time.txt', 'real 0\nuser 0\nsys 0\n'),
             'failed_job': ('job.status', '1'), 'failed_collection': ('collection.status', '1')}
    if change in paths:
        path, value = paths[change]; (root / 'result' / path).write_text(value)
    elif change == 'no_shutdown': (root / 'uartlog').write_text('no shutdown')
    else:
        d = b.read_json(completion)
        key, value = {'manager': ('returncode', 1), 'driver': ('driver_sha256', '0' * 64),
                      'phase': ('phase', 'confirmation'), 'lease': ('worker_lease_held', False),
                      'expired': ('started_at', 1400)}[change]
        d[key] = value; write(completion, d)
    with pytest.raises(ValueError): r.collect(*collected)


def test_no_dispatch_or_build_cli():
    import sys
    from examples.rocket_cost_model.saturn_spec.__main__ import main
    for command in ('run', 'build', 'build-gcc', 'build-spec'):
        with pytest.MonkeyPatch.context() as patch:
            patch.setattr(sys, 'argv', ['saturn-spec', command])
            with pytest.raises(SystemExit) as exc:
                main()
            assert exc.value.code == 2


def test_source_status_only_allows_named_runtime_installs():
    from examples.rocket_cost_model.saturn_spec.platform import (
        validate_source_status, _spec_workload_names, _application_stage_names)
    admitted = sorted(_spec_workload_names())[0]
    validate_source_status('?? deploy/workloads/' + admitted + '.json\n', 'sims/firesim')
    app_stages = _application_stage_names()
    assert len(app_stages) == 9
    assert 'saturn-spec-c8540ab246616465d4bb4fb1' in app_stages
    assert 'saturn-spec-0208946cebb90a2376e1f8e0' in app_stages
    consumed = 'saturn-generic-c-636d7a86c617a96d7fc3043c'
    validate_source_status(
        '?? deploy/workloads/' + consumed + '.json\n'
        '?? deploy/workloads/' + consumed + '/README\n', 'sims/firesim')
    # Poster N12 sample003 was consumed by a Linux panic after two roles.
    # Its exact descriptor and README remain source-audit-only; they do not
    # authorize rebuilding or retrying that stage.
    poster_sample003 = 'saturn-generic-c-b1068df5de302701f98c8ef2'
    validate_source_status(
        '?? deploy/workloads/' + poster_sample003 + '.json\n'
        '?? deploy/workloads/' + poster_sample003 + '/README\n', 'sims/firesim')
    poster_sample001 = 'saturn-generic-c-874f855f2b71dae7aff800a0'
    validate_source_status(
        '?? deploy/workloads/' + poster_sample001 + '.json\n'
        '?? deploy/workloads/' + poster_sample001 + '/README\n', 'sims/firesim')
    completed_s2102 = 'saturn-generic-c-79643177d82437e7adefa9c4'
    validate_source_status(
        '?? deploy/workloads/' + completed_s2102 + '.json\n'
        '?? deploy/workloads/' + completed_s2102 + '/README\n', 'sims/firesim')
    reverse_sample002 = 'saturn-generic-c-eab6dae9d944f343c6645690'
    validate_source_status(
        '?? deploy/workloads/' + reverse_sample002 + '.json\n'
        '?? deploy/workloads/' + reverse_sample002 + '/README\n', 'sims/firesim')
    direct_generalization_worker2 = 'saturn-generic-c-6bf9d97d673056d06b83cc77'
    validate_source_status(
        '?? deploy/workloads/' + direct_generalization_worker2 + '.json\n'
        '?? deploy/workloads/' + direct_generalization_worker2 + '/README\n', 'sims/firesim')
    # Completed round20 load-request sample001; source-status retention only.
    round20_load_request = 'saturn-generic-c-37b60f3d12524ce60419432a'
    validate_source_status(
        '?? deploy/workloads/' + round20_load_request + '.json\n'
        '?? deploy/workloads/' + round20_load_request + '/README\n', 'sims/firesim')
    # Completed balanced comprehensive-V2 sample001; retention is not retry
    # permission and applies only to this descriptor and its README.
    threeway_sample001 = 'saturn-generic-c-6d573b0e1fae3a3e3bb0ec4f'
    validate_source_status(
        '?? deploy/workloads/' + threeway_sample001 + '.json\n'
        '?? deploy/workloads/' + threeway_sample001 + '/README\n', 'sims/firesim')
    failed_s112 = 'saturn-generic-c-3ec5ec50fd64a8dfada27e8a'
    validate_source_status(
        '?? deploy/workloads/' + failed_s112 + '.json\n'
        '?? deploy/workloads/' + failed_s112 + '/README\n', 'sims/firesim')
    # DIV/REM element3 N=12 worker1 sample001 panicked before benchmark entry;
    # retain its exact generated descriptor only, not as retry permission.
    failed_divrem = 'saturn-generic-c-e9e912623834046ec4f0f6d2'
    validate_source_status(
        '?? deploy/workloads/' + failed_divrem + '.json\n'
        '?? deploy/workloads/' + failed_divrem + '/README\n', 'sims/firesim')
    # Consumed i010 descriptors are retained only to let the frozen i009
    # cleanup validate the pinned checkout; they do not authorize dispatch.
    for consumed_i010 in (
            'saturn-generic-c-42096d9b6fdbdea683fae5ac',
            'saturn-generic-c-5e095a866b3cad8e136036cf'):
        validate_source_status(
            '?? deploy/workloads/' + consumed_i010 + '.json\n'
            '?? deploy/workloads/' + consumed_i010 + '/README\n', 'sims/firesim')
    for retained_worker1 in (
            'saturn-generic-c-00ee209597d1fccf8ae46f85',
            'saturn-generic-c-3fd5b3cc15620cac3620d8f8',
            'saturn-generic-c-4299477f8fb25788f3e4a711',
            'saturn-generic-c-4dc92f3e83778f9931447f7f',
            'saturn-generic-c-5851b312935a4de88743d0eb',
            'saturn-generic-c-76185c74f9d819a17a24582b',
            'saturn-generic-c-8f9f6bd4a65e6b839b4c7fdb',
            'saturn-generic-c-b50e9ffb129fab0ebbc98f8c',
            'saturn-generic-c-b9e5e0016fdd465e079d33e6',
            'saturn-generic-c-c31ba89cbbf08e011c082dd5',
            'saturn-generic-c-d9a83f9ae6eb12dcc60cf61c'):
        validate_source_status(
            '?? deploy/workloads/' + retained_worker1 + '.json\n'
            '?? deploy/workloads/' + retained_worker1 + '/README\n', 'sims/firesim')
    # These two exact descriptors are bound to preserved pre-workload panic
    # receipts for the portable TSVC v2 batch. Their retention is not retry
    # permission and must not admit a nearby or inferred descriptor ID.
    for failed_v2 in (
            'saturn-generic-c-076c6e62b68c8af9e421caf7',
            'saturn-generic-c-6d5d7f9d471c43ed4fa1bfd3'):
        validate_source_status(
            '?? deploy/workloads/' + failed_v2 + '.json\n'
            '?? deploy/workloads/' + failed_v2 + '/README\n', 'sims/firesim')
    for status in [' M sim/src/main/scala/Changed.scala\n', '?? sim/new.scala\n',
                   '?? deploy/workloads/unknown.json\n',
                   '?? deploy/workloads/saturn-generic-c-3ec5ec50fd64a8dfada27e8a-extra.json\n',
                   '?? deploy/workloads/saturn-generic-c-636d7a86c617a96d7fc3044.json\n',
                   '?? deploy/workloads/saturn-generic-c-79643177d82437e7adefa9c5.json\n',
                   '?? deploy/workloads/saturn-generic-c-eab6dae9d944f343c6645691.json\n',
                   '?? deploy/workloads/saturn-generic-c-6bf9d97d673056d06b83cc78.json\n',
                   '?? deploy/workloads/saturn-generic-c-37b60f3d12524ce60419432b.json\n',
                   '?? deploy/workloads/saturn-generic-c-6d573b0e1fae3a3e3bb0ec50.json\n',
                   '?? deploy/workloads/saturn-generic-c-076c6e62b68c8af9e421caf7-extra.json\n',
                   '?? deploy/workloads/saturn-generic-c-6d5d7f9d471c43ed4fa1bfd4-extra.json\n',
                   '?? deploy/workloads/saturn-generic-c-b1068df5de302701f98c8ef2-extra.json\n',
                   '?? deploy/workloads/saturn-generic-c-874f855f2b71dae7aff800a0-extra.json\n',
                   '?? deploy/workloads/saturn-spec-' + 'a' * 24 + '.json\n',
                   '?? deploy/workloads/' + admitted + '/unexpected.py\n']:
        with pytest.raises(ValueError): validate_source_status(status, 'sims/firesim')
    with pytest.raises(ValueError):
        validate_source_status(
            '?? deploy/workloads/saturn-generic-c-e9e912623834046ec4f0f6d3.json\n',
            'sims/firesim')
    fresh = 'saturn-spec-' + 'a' * 24
    validate_source_status('?? deploy/workloads/' + fresh + '.json\n', 'sims/firesim',
                           allowed_workload=fresh)


def test_execution_guard_refuses_unconstructed_guest(staged, monkeypatch):
    from examples.rocket_cost_model.saturn_spec import execution
    guard = execution.guard
    out, _, site = staged
    monkeypatch.setattr(execution, "verify_platform", lambda path, **_kwargs: site)
    # Fails locally before any SSH or manager command is possible.
    with pytest.raises(FileNotFoundError):
        with guard(out, 'runworkload'):
            pytest.fail('cannot execute an unconstructed guest')


def test_hardlinked_input_rejected(incoming):
    import os
    root, _ = incoming
    p = root / 'payload/input.dat'
    os.link(p, root.parent / 'external-link')
    with pytest.raises(ValueError, match='hard links'): verify(root)


def test_independent_elf_audit_rejects_legacy_gcc(monkeypatch, tmp_path):
    def read_tool(argv, **kwargs):
        option = argv[1]
        output = {'-h': 'ELF64 little endian RISC-V double-float ABI', '-A': 'Tag_RISCV_arch: "rv64i2p1"',
                  '-l': 'LOAD', '-p': 'GCC: (GNU) 13.2.0'}[option]
        return subprocess.CompletedProcess(argv, 0, stdout=output, stderr='')
    monkeypatch.setattr(b.subprocess, 'run', read_tool)
    with pytest.raises(ValueError, match='GCC 15.1'):
        b.inspect_elf(tmp_path / 'not-executed', 'readelf', 'objdump')


def test_preflight_refuses_busy_worker(monkeypatch, tmp_path):
    from examples.rocket_cost_model.saturn_spec import platform
    site = {'worker_id': 'unit-worker', 'worker_ip': '127.0.0.1', 'ssh_key': '/private/key', 'known_hosts': '/private/known_hosts'}
    monkeypatch.setattr(platform, 'verify_platform', lambda path, **_kwargs: site)
    def busy(argv, **kwargs):
        assert 'StrictHostKeyChecking=yes' in argv
        assert 'flock -n' in argv[-1]
        raise subprocess.CalledProcessError(1, argv, stderr='worker lock occupied')
    monkeypatch.setattr(platform.subprocess, 'run', busy)
    with pytest.raises(subprocess.CalledProcessError): platform.preflight(tmp_path / 'platform.json')


@pytest.mark.parametrize("exit_code", [0, 2])
def test_native_guard_records_real_task_and_prevents_reuse(collected, staged, monkeypatch, exit_code):
    import io
    import time
    from examples.rocket_cost_model.saturn_spec import execution
    out, image, _, preflight, _, _ = collected
    _, plan, site = staged
    monkeypatch.setattr(execution, 'verify_platform', lambda path, **_kwargs: site)
    write(out / 'image-receipt.json', b.read_json(image))
    pf = b.read_json(preflight); pf['checked_at'] = time.time(); write(out / 'preflight.json', pf)
    image_data = b.read_json(image)
    installed = Path(site['chipyard_root']) / 'sims/firesim/deploy/workloads' / (plan['name'] + '.json')
    write(installed, {'benchmark_name': plan['name'], 'common_rootfs': image_data['rootfs'],
                      'common_bootbinary': image_data['bootbinary']})
    class Lease:
        def __init__(self):
            self.stdin = io.StringIO(); self.stdout = io.StringIO('SATURN_SPEC_LEASE\n'); self.stderr = io.StringIO()
        def poll(self): return None
        def wait(self, timeout): return 0
    monkeypatch.setattr(execution.subprocess, 'Popen', lambda *args, **kw: Lease())
    monkeypatch.setattr(execution.subprocess, 'run', lambda *args, **kw: subprocess.CompletedProcess(args, 0))
    with execution.guard(out, 'infrasetup'):
        pass  # no real manager or hardware is invoked by this unit fixture
    with pytest.raises(SystemExit):
        with execution.guard(out, 'runworkload'):
            raise SystemExit(exit_code)
    completed = b.read_json(out / 'runworkload-completion.json')
    assert completed['returncode'] == exit_code and completed['worker_lease_held']
    with pytest.raises(ValueError, match='already attempted'):
        with execution.guard(out, 'runworkload'): pass
    # An explicitly diagnostic replay keeps the consumed original records and
    # uses fresh guarded audit records that can never be performance receipts.
    original = (out / 'runworkload-completion.json').read_bytes()
    audit = out.parent / 'diagnostic-audit'; audit.mkdir()
    runtime = audit / 'runtime.yaml'; runtime.write_text('diagnostic runtime fixture\n')
    write(audit / 'preflight.json', pf)
    for task in ('infrasetup', 'runworkload'):
        with execution.guard(out, task, diagnostic_audit=audit, diagnostic_runtime=runtime):
            pass
    completed = b.read_json(audit / 'runworkload-completion.json')
    assert completed['diagnostic_replay'] is True
    assert completed['diagnostic_runtime_sha256'] == b.sha(runtime)
    assert (out / 'runworkload-completion.json').read_bytes() == original
    with pytest.raises(ValueError, match='already attempted'):
        with execution.guard(out, 'runworkload', diagnostic_audit=audit, diagnostic_runtime=runtime): pass


def test_reject_stale_validated_invocation(incoming):
    root, m = incoming
    m['argv'].append('different-work-size')
    write(root / 'manifest.json', m)
    with pytest.raises(ValueError, match='producer validation'): verify(root)


def make_v2_bundle(root, m, *, candidate=False, candidate_scope='saturn-vectorizer',
                   patch_file='gcc/tree-vectorizer.cc'):
    role = '3-saturn-aware' if candidate else '2-generic-vector'
    candidate_id = 'c' * 64 if candidate else None
    tune = 'saturn-refv256d128' if candidate else 'rocket'
    _, flags, _ = role_settings(role, candidate_id[:32] if candidate else None,
                                target_tune=tune)
    compiler_path = root / m['compiler_manifest']
    compiler = b.read_json(compiler_path)
    provenance = {
        'gcc_revision': b.GCC_REVISION, 'role': role,
        'compiler_sha256': 'a' * 64, 'snapshot_id': candidate_id or 'b' * 64,
        'target_tune': tune, 'target_flags': flags,
        'baseline_gcc_sha256': b.BASELINE_GCC_SHA,
        'source_archive_sha256': 'd' * 64, 'pristine_riscv_cc_sha256': 'e' * 64,
        'frontend_hashes': {'bin/riscv64-unknown-linux-gnu-gcc': 'a' * 64},
        'candidate_id': candidate_id,
        'model_identity': {'kind': 'no-op-control-v1'} if not candidate else {'model_id': 'fixture'},
    }
    provenance_path = root / 'metadata/build-provenance.json'
    provenance_path.parent.mkdir(parents=True, exist_ok=True)
    write(provenance_path, provenance)
    compiler.update({'role': role, 'target_tune': tune, 'target_flags': flags,
                     'compiler_sha256': 'a' * 64,
                     'snapshot_id': candidate_id or 'b' * 64,
                     'candidate_id': candidate_id,
                     'build_provenance': 'metadata/build-provenance.json',
                     'build_provenance_sha256': b.sha(provenance_path),
                     'model_manifest': None, 'model_manifest_sha256': None,
                     'model_patch': None, 'patch_sha256': None})
    if candidate:
        patch_path = root / 'metadata/model.patch'
        patch_path_text = (
            f'diff --git a/{patch_file} b/{patch_file}\n'
            f'--- a/{patch_file}\n'
            f'+++ b/{patch_file}\n'
            '@@ -1 +1 @@\n'
            '-int test_cost = 1;\n'
            '+int test_cost = 2;\n'
        )
        patch_path.write_text(patch_path_text)
        patch_digest = b.sha(patch_path)
        model_path = root / 'metadata/model.json'
        model = {
            'schema': 'saturn-gcc-structural-patch-v1',
            'gcc_revision': b.GCC_REVISION,
            'model_id': 'fixture',
            'model_version': 1,
            'scope': candidate_scope,
            'target_tune': tune,
            'rationale': 'fixture rationale',
            'hardware_hypothesis': 'fixture hardware hypothesis',
            'predicted_codegen_change': 'fixture code generation prediction',
            'review': {'status': 'approved', 'reviewer': 'unit fixture',
                       'reviewed_patch_sha256': patch_digest},
            'patch_sha256': patch_digest,
            'files': [{
                'path': patch_file,
                'before_sha256': 'a' * 64,
                'after_sha256': 'b' * 64,
            }],
        }
        provenance['model_identity'] = {k: model[k] for k in
            ('model_id', 'model_version', 'scope', 'target_tune', 'gcc_revision', 'patch_sha256')}
        write(provenance_path, provenance)
        compiler['build_provenance_sha256'] = b.sha(provenance_path)
        write(model_path, model)
        compiler.update({'model_manifest': 'metadata/model.json',
                         'model_manifest_sha256': b.sha(model_path),
                         'model_patch': 'metadata/model.patch',
                         'patch_sha256': patch_digest})
    write(compiler_path, compiler)
    m.update({'schema_version': 2, 'role': role,
              'candidate_id': candidate_id[:32] if candidate else None})
    validation_path = root / m['validation_manifest']
    validation = b.read_json(validation_path)
    validation.update({'role': role,
                       'compiler_manifest_sha256': b.sha(compiler_path)})
    write(validation_path, validation)
    m['files_sha256'] = {p.relative_to(root).as_posix(): b.sha(p)
                         for p in root.rglob('*') if p.is_file() and p.name != 'manifest.json'}
    write(root / 'manifest.json', m)


@pytest.mark.parametrize('candidate', [False, True])
def test_v2_compiler_provenance_is_admitted(incoming, candidate):
    root, m = incoming
    make_v2_bundle(root, m, candidate=candidate)
    assert verify(root)['schema_version'] == 2


def test_v2_rejects_substituted_structural_patch(incoming):
    root, m = incoming
    make_v2_bundle(root, m, candidate=True)
    (root / 'metadata/model.patch').write_bytes(b'substituted patch')
    m['files_sha256']['metadata/model.patch'] = b.sha(root / 'metadata/model.patch')
    write(root / 'manifest.json', m)
    with pytest.raises(ValueError, match='structural model identity'):
        verify(root)


def test_v2_enforces_declared_scope_allowlist(incoming):
    root, m = incoming
    make_v2_bundle(root, m, candidate=True, candidate_scope='riscv-backend')
    with pytest.raises(ValueError, match='outside the riscv-backend allowlist'):
        verify(root)


def test_stage_rejects_swapped_platform_binding(staged):
    out, plan, _ = staged
    plan['expected_bootbinary_sha256'] = '0' * 64
    write(out / 'plan.json', plan)
    with pytest.raises(ValueError, match='binding differs'): s.verify_stage(out)


@pytest.fixture
def published_archive(tmp_path, monkeypatch):
    import io
    import tarfile
    from examples.rocket_cost_model.saturn_spec import published
    data = {'roles/1-scalar/exchange2_s': b'scalar unit fixture, never executable',
            'roles/2-generic-vector/exchange2_s': b'vector unit fixture, never executable',
            'inputs/puzzles.txt': b'unit fixture', 'inputs/control': b'0\n',
            'expected/s.txt': b'x' * 855}
    hashes = {k: __import__('hashlib').sha256(v).hexdigest() for k, v in data.items()}
    monkeypatch.setattr(published, 'PUBLISHED_ELFS', {r: hashes['roles/' + r + '/exchange2_s']
                                                    for r in ('1-scalar', '2-generic-vector')})
    monkeypatch.setattr(published, 'PUBLISHED_OUTPUT', hashes['expected/s.txt'])
    manifest = {'schema_version': 1, 'workload': {'benchmark': '648.exchange2_s', 'size': 'test', 'source': 'SPEC CPU2017'},
        'target': {'config': 'REFV256D128RocketConfig', 'firesim_config': 'FireSimREFV256D128RocketConfig', 'vlen': 256, 'dlen': 128},
        'roles': {r: {'label': role_settings(r)[0], 'target_flags': role_settings(r)[1],
                      'archive_path': 'roles/' + r + '/exchange2_s', 'binary_sha256': h}
                  for r, h in published.PUBLISHED_ELFS.items()},
        'files': {k: {'sha256': hashes[k], 'bytes': len(data[k])} for k in ('inputs/puzzles.txt', 'inputs/control', 'expected/s.txt')}}
    data['manifest.json'] = json.dumps(manifest).encode()
    path = tmp_path / 'unit.tar'
    with tarfile.open(path, 'w') as tf:
        for name, content in data.items():
            info = tarfile.TarInfo(name); info.size = len(content); tf.addfile(info, io.BytesIO(content))
    monkeypatch.setattr(published, 'PUBLISHED_ARCHIVE_SHA', b.sha(path))
    monkeypatch.setattr(published, 'inspect_elf', lambda p, *args: {
        'riscv_arch': 'unit-audit-not-real-ELF', 'static_rvv_instruction_count': 0 if '1-scalar' in str(p) else 5452})
    return path


def test_published_archive_is_only_quarantined(published_archive, tmp_path):
    from examples.rocket_cost_model.saturn_spec import published
    dest = published.intake_archive(published_archive, tmp_path / 'quarantine', 'r', 'o')
    receipt = b.read_json(dest / 'PENDING_METADATA.json')
    assert receipt['image_staging_allowed'] is False
    assert receipt['state'] == 'payload_verified_pending_required_metadata'
    assert not (dest / 'intake.json').exists()


def test_published_archive_rejects_changed_bytes(published_archive, tmp_path):
    from examples.rocket_cost_model.saturn_spec import published
    with published_archive.open('ab') as f: f.write(b'tampered')
    with pytest.raises(ValueError, match='published'):
        published.intake_archive(published_archive, tmp_path / 'quarantine', 'r', 'o')


def test_reject_nonbaseline_compiler_hash(incoming):
    root, m = incoming
    p = root / m['compiler_manifest']; c = b.read_json(p); c['compiler_sha256'] = 'f' * 64
    write(p, c); m['files_sha256'][m['compiler_manifest']] = b.sha(p)
    write(root / 'manifest.json', m)
    with pytest.raises(ValueError, match='baseline compiler hash'): verify(root)


def test_adapter_missing_environment_does_not_consume_attempt(staged):
    import os
    import sys
    out = staged[0] if isinstance(staged, tuple) else staged
    script = Path(out) / 'native-manager-staged.py'
    env = dict(os.environ)
    env.pop('FIRESIM_SOURCED', None)
    result = subprocess.run([sys.executable, str(script), 'infrasetup'], env=env,
                            capture_output=True, text=True)
    assert result.returncode != 0
    assert 'Source the pinned FireSim' in result.stderr
    assert not (Path(out) / 'infrasetup.started.json').exists()


def test_fresh_roles_clear_fpga_dram(staged):
    out, plan, site = staged
    runtime = yaml.safe_load((out / 'config_runtime.yaml').read_text())
    assert runtime['host_debug']['zero_out_dram'] is True
    assert runtime['metasimulation']['metasimulation_enabled'] is False


def test_diagnostic_stage_is_core_enabled_and_not_performance(staged, tmp_path):
    out, plan, site = staged
    helper = tmp_path / 'launcher'
    helper.write_bytes(b'unit-only adapter identity')
    diagnostic = tmp_path / 'diagnostic'
    p = s.stage(plan['snapshot'], plan['platform'], diagnostic, 'diagnostic', 0,
                diagnostic_launcher=helper)
    assert p['identity']['protocol'] == 'diagnostic-ptrace-core-v1'
    assert s.verify_stage(diagnostic)['image_id'] == p['image_id']
    runner = (diagnostic / 'overlay/root/saturn-spec/run.sh').read_text()
    assert 'ulimit -c unlimited' in runner
    assert '/proc/sys/kernel/core_pattern' in runner
    import shlex
    manifest = b.read_json(diagnostic / 'overlay/root/saturn-spec/bundle/manifest.json')
    assert '/fault-capture /root/saturn-spec/result ' + shlex.join(manifest['argv']) in runner
    assert '/bin/busybox time' not in runner
    subprocess.run(['sh', '-n', str(diagnostic / 'overlay/root/saturn-spec/run.sh')], check=True)
    with pytest.raises(ValueError, match='diagnostic runs cannot enter performance'):
        r.collect(diagnostic, None, None, None, None, None)
    with pytest.raises(ValueError, match='normal stages forbid'):
        s.stage(plan['snapshot'], plan['platform'], tmp_path / 'invalid', 'baseline', 0,
                diagnostic_launcher=helper)


def test_nab_repeat_is_explicit_diagnostic_and_preserves_bundle(staged, tmp_path, monkeypatch):
    out, plan, site = staged
    helper = tmp_path / 'launcher'
    helper.write_bytes(riscv64_static_elf_fixture())
    with pytest.raises(ValueError, match='frozen NAB workload'):
        s.stage(plan['snapshot'], plan['platform'], tmp_path / 'wrong-benchmark', 'diagnostic', 0,
                diagnostic_launcher=helper, diagnostic_kind='nab-repeat')
    with pytest.raises(ValueError, match='forbidden for performance'):
        s.stage(plan['snapshot'], plan['platform'], tmp_path / 'performance', 'search', 0,
                diagnostic_launcher=helper, diagnostic_kind='nab-repeat')
    verify = s.verify
    def nab_manifest(*args):
        return {**verify(*args), 'benchmark': '644.nab_s'}
    monkeypatch.setattr(s, 'verify', nab_manifest)
    diagnostic = tmp_path / 'repeat'
    p = s.stage(plan['snapshot'], plan['platform'], diagnostic, 'diagnostic', 0,
                diagnostic_launcher=helper, diagnostic_kind='nab-repeat')
    assert p['identity']['protocol'] == 'diagnostic-nab-repeat-v1'
    assert s.verify_stage(diagnostic)['image_id'] == p['image_id']
    runner = (diagnostic / 'overlay/root/saturn-spec/run.sh').read_text()
    assert '/root/saturn-spec/nab-repeat ' in runner
    assert 'fault-capture' not in runner
    assert 'core_pattern' not in runner
    assert 'collection.status' in runner
    assert s.files_hashes(diagnostic / 'overlay/root/saturn-spec/bundle') == s.files_hashes(
        Path(plan['snapshot']) / 'bundle')
    with pytest.raises(ValueError, match='diagnostic runs cannot enter performance'):
        r.collect(diagnostic, None, None, None, None, None)


def test_nab_repeat_rejects_host_elf(staged, tmp_path, monkeypatch):
    _, plan, _ = staged
    verify = s.verify
    monkeypatch.setattr(s, 'verify', lambda *args: {**verify(*args), 'benchmark': '644.nab_s'})
    helper = tmp_path / 'host-launcher'
    helper.write_bytes(b'ELF x86-64 host executable')
    with pytest.raises(ValueError, match='little-endian ELF64 RISC-V'):
        s.stage(plan['snapshot'], plan['platform'], tmp_path / 'host-launcher-stage', 'diagnostic', 0,
                diagnostic_launcher=helper, diagnostic_kind='nab-repeat')
