"""Failure recording must survive exhausted space without replaying hardware."""

import errno
from pathlib import Path
from types import SimpleNamespace

import pytest

from chia.chipyard import storage_guard as guard
from examples.boom_cost_model.optimize import save


@pytest.mark.parametrize('code', [errno.ENOSPC, errno.EDQUOT])
def test_reserved_blocks_allow_failure_metadata_and_prevent_more_dispatch(tmp_path, monkeypatch, code):
    original = Path.write_text
    attempts = []
    def write(path, data, *args, **kwargs):
        attempts.append(path)
        if len(attempts) == 1:
            raise OSError(code, 'simulated exhausted space')
        return original(path, data, *args, **kwargs)
    with guard.result_write_reserve(tmp_path, reserve_bytes=4096, minimum_free_bytes=1):
        reserve, = tmp_path.glob('.result-write-reserve-*')
        assert reserve.stat().st_blocks * 512 >= 4096
        monkeypatch.setattr(Path, 'write_text', write)
        save(tmp_path / 'failure.json', {'preserved': True})
        assert 'true' in (tmp_path / 'failure.json').read_text()
        assert len(attempts) == 2 and reserve.stat().st_size == 0
        with pytest.raises(guard.StorageUnavailable):
            guard.check_before_dispatch(tmp_path)
    assert not list(tmp_path.glob('.result-write-reserve-*'))


def test_normal_writes_keep_reserve_and_cleanup_on_exception(tmp_path):
    with pytest.raises(RuntimeError, match='controller stopped'):
        with guard.result_write_reserve(tmp_path, reserve_bytes=4096, minimum_free_bytes=1):
            save(tmp_path / 'measurement.json', {'correct': True})
            assert next(tmp_path.glob('.result-write-reserve-*')).stat().st_size == 4096
            guard.check_before_dispatch(tmp_path)
            raise RuntimeError('controller stopped')
    assert not list(tmp_path.glob('.result-write-reserve-*'))


def test_unrelated_permission_errors_and_paths_cannot_consume_reserve(tmp_path):
    owned = tmp_path / 'owned'
    with guard.result_write_reserve(owned, reserve_bytes=4096, minimum_free_bytes=1):
        assert not guard.release_for_write_failure(owned / 'record.json', OSError(errno.EACCES, 'permission'))
        assert not guard.release_for_write_failure(tmp_path / 'elsewhere.json', OSError(errno.ENOSPC, 'full'))
        assert next(owned.glob('.result-write-reserve-*')).stat().st_size == 4096


def test_headroom_loss_blocks_dispatch_before_reserve_is_needed(tmp_path, monkeypatch):
    with guard.result_write_reserve(tmp_path, reserve_bytes=4096, minimum_free_bytes=1):
        monkeypatch.setattr(guard.shutil, 'disk_usage', lambda _: SimpleNamespace(free=0))
        with pytest.raises(guard.StorageUnavailable):
            guard.check_before_dispatch(tmp_path)
        assert next(tmp_path.glob('.result-write-reserve-*')).stat().st_size == 4096


def test_low_space_prevents_launch_and_does_not_leave_a_file(tmp_path, monkeypatch):
    monkeypatch.setattr(guard.shutil, 'disk_usage', lambda _: SimpleNamespace(free=0))
    with pytest.raises(guard.StorageUnavailable):
        with guard.result_write_reserve(tmp_path, reserve_bytes=4096):
            pytest.fail('must not enter controller')
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize('spent', [False, True])
def test_measurement_queue_never_submits_after_storage_loss(tmp_path, monkeypatch, spent):
    from examples.boom_cost_model import optimize
    name = 'workload-641.leela_s'
    ex = object.__new__(optimize.Experiment)
    ex.directory = tmp_path
    ex.workers = [{'instance_id': 'i-test', 'node_id': 'node', 'current_ip': '192.0.2.1'}]
    ex.hardware = {}
    ex.config = {'benchmarks': ['641.leela_s']}
    (tmp_path / 'config_runtime.yaml').write_text('fixed-runtime')
    job = SimpleNamespace(json_name=name+'.json')
    workload = SimpleNamespace(json_name='workload.json', split=lambda: [job])
    monkeypatch.setattr(optimize, 'workload_fingerprints', SimpleNamespace(chia_remote=lambda _: {name: {}}))
    monkeypatch.setattr(optimize, 'get', lambda value: value)
    submitted = []
    monkeypatch.setattr(optimize, 'fpga_stage', SimpleNamespace(options=lambda **kwargs: submitted.append(kwargs)))
    with guard.result_write_reserve(tmp_path, reserve_bytes=4096, minimum_free_bytes=1):
        if spent:
            assert guard.release_for_write_failure(tmp_path/'failure.json', OSError(errno.ENOSPC, 'full'))
        else:
            monkeypatch.setattr(guard.shutil, 'disk_usage', lambda _: SimpleNamespace(free=0))
        with pytest.raises(guard.StorageUnavailable):
            ex.measure_jobs(workload, tmp_path/'screen/train/0', 'train', 0, {})
        assert not submitted
        assert not list(tmp_path.rglob('submission.json'))
