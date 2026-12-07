"""Bound build helpers and artifacts must travel together to older workers."""

import pickle
import builtins

from ray import cloudpickle

from chia.chipyard import riscv_build_node, firemarshal_node, state_def
from examples.boom_cost_model import tasks  # Registers this example's worker modules.


def test_build_node_and_permission_artifact_ignore_stale_worker_classes(tmp_path, monkeypatch):
    node = riscv_build_node.RiscvBuildNode()
    artifact = state_def.ProgramBuildArtifact(files={'x':b'data'}, success=True,
        stdout='', stderr='', returncode=0, modes={'x':0o755})
    payload = cloudpickle.dumps((node, artifact, firemarshal_node.FireMarshalNode()))
    class StaleNode:
        @staticmethod
        def _collect(*_): return {'old':b'old'}
    class StaleArtifact:
        pass
    monkeypatch.setattr(riscv_build_node, 'RiscvBuildNode', StaleNode)
    monkeypatch.setattr(state_def, 'ProgramBuildArtifact', StaleArtifact)
    monkeypatch.setattr(firemarshal_node, 'FireMarshalNode', StaleNode)
    restored, result, composer = pickle.loads(payload)
    (tmp_path/'x').write_bytes(b'data')
    (tmp_path/'x').chmod(0o755)
    files, modes = restored._collect(str(tmp_path), ['x'])
    assert files == result.files == {'x':b'data'}
    assert modes == result.modes == {'x':0o755}
    overlay = tmp_path/'overlay'
    composer._write_overlay(files, modes, str(overlay))
    assert (overlay/'x').read_bytes() == b'data'
    assert (overlay/'x').stat().st_mode & 0o777 == 0o755


def test_worker_guard_is_transported_without_a_lazy_module_import(monkeypatch):
    original_import = builtins.__import__
    def guarded_import(name, *args, **kwargs):
        if name == 'chia.cluster.loopback':
            raise ModuleNotFoundError(name)
        return original_import(name, *args, **kwargs)
    monkeypatch.setattr(builtins, '__import__', guarded_import)
    payload = cloudpickle.dumps(tasks.require_guard)
    guard = pickle.loads(payload)
    # The actual policy must still run and fail closed without the preload.
    monkeypatch.delenv('CHIA_LOOPBACK_BIND_IP', raising=False)
    import pytest
    with pytest.raises(RuntimeError, match='guard must be loaded'):
        guard()
