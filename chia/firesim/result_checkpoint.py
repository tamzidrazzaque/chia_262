"""Keep completed FPGA results recoverable independently of Ray object storage."""

from dataclasses import fields
import hashlib
import json
from pathlib import Path
import tempfile
import time

from chia.firesim.runtime_policy import validate_fpga_status
from chia.firesim.state_def import SimJobResult

CHECKPOINT_NAME = 'chia-result.json'


def execution_identity(job, bitstream, config, execution_id=None):
    return {'job': job.json_name, 'execution_id': execution_id,
        'job_archive_sha256': hashlib.sha256(job.archive).hexdigest(),
        'job_archive_uri': job.archive_uri, 'AGFI': bitstream.agfi,
        'quintuplet': bitstream.quintuplet,
        'driver_sha256': hashlib.sha256(bitstream.driver_bytes or b'').hexdigest(),
        'driver_uri': bitstream.driver_uri,
        'runtime_sha256': hashlib.sha256(json.dumps(config.sections if config else {},
                                                   sort_keys=True).encode()).hexdigest()}


def _output_path(directory, name):
    relative = Path(name)
    if relative.is_absolute() or not relative.parts or '..' in relative.parts:
        raise ValueError('invalid checkpoint output path')
    path = directory
    for part in relative.parts:
        path = path / part
        if path.is_symlink():
            raise ValueError('checkpoint output must not follow a symlink')
    if not path.is_file():
        raise ValueError('checkpoint output is missing')
    return path


def write_result_checkpoint(result, job, bitstream, config, results_root, execution_id=None):
    """Bind already-collected files to the exact execution before returning to Ray.

    Existing output files are retained in place; only a small atomic metadata
    record is added. This does not execute or retry any FPGA workload.
    """
    if not result.success or result.benchmark_name != Path(job.json_name).stem:
        raise ValueError('cannot checkpoint an unsuccessful or different job')
    validate_fpga_status(result.fpga_status_before_run, bitstream.agfi)
    candidates = sorted(p for p in Path(results_root).iterdir()
                        if p.is_dir() and not p.is_symlink() and p.name.endswith(result.benchmark_name))
    if not candidates:
        raise ValueError('completed result directory missing')
    directory = candidates[-1]
    hashes = {}
    for name, data in result.outputs.items():
        digest = hashlib.sha256(data).hexdigest()
        if hashlib.sha256(_output_path(directory, name).read_bytes()).hexdigest() != digest:
            raise ValueError('collected result differs from persisted output')
        hashes[name] = digest
    if not hashes:
        raise ValueError('cannot checkpoint empty outputs')
    record = {'version': 1, 'at': time.time(),
        'identity': execution_identity(job, bitstream, config, execution_id),
        'result': {f.name: getattr(result, f.name) for f in fields(result) if f.name != 'outputs'},
        'output_hashes': hashes}
    with tempfile.NamedTemporaryFile(mode='w',dir=directory,prefix='.chia-result-',delete=False) as out:
        temporary = Path(out.name)
        json.dump(record,out,indent=2);out.write('\n');out.flush()
    temporary.replace(directory / CHECKPOINT_NAME)
    return str(directory / CHECKPOINT_NAME)


def read_result_checkpoint(path, expected_identity, node_id, ip, shell):
    """Recheck identities, target evidence and every byte before native validation."""
    path = Path(path)
    if path.is_symlink() or not path.is_file():
        raise ValueError('invalid result checkpoint')
    record = json.loads(path.read_text())
    if record.get('version') != 1 or record.get('identity') != expected_identity:
        raise ValueError('checkpoint execution identity differs')
    result = record['result']
    if not result['success'] or result['node_id'] != node_id or result['ip'] != ip:
        raise ValueError('checkpoint came from another worker or failed job')
    if result['benchmark_name'] != Path(expected_identity['job']).stem:
        raise ValueError('checkpoint benchmark differs')
    validate_fpga_status(result['fpga_status_before_run'],expected_identity['AGFI'],shell)
    outputs = {}
    if not record['output_hashes']:
        raise ValueError('checkpoint outputs missing')
    for name, digest in record['output_hashes'].items():
        data = _output_path(path.parent,name).read_bytes()
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError('checkpoint output bytes changed')
        outputs[name] = data
    return SimJobResult(**result,outputs=outputs)
