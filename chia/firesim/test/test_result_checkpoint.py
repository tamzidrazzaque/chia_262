from copy import deepcopy
from pathlib import Path

import pytest

from chia.chipyard.state_def import FireMarshalArtifact
from chia.firesim.fs_bitstream import FSBitstream
from chia.firesim.state_def import RunConfig, SimJobResult
from chia.firesim.result_checkpoint import (execution_identity, write_result_checkpoint,
                                           read_result_checkpoint)


def sample(tmp_path):
    directory=tmp_path/'2026-11-20--job';directory.mkdir()
    (directory/'output').mkdir();(directory/'output/result.csv').write_bytes(b'time\n4.0\n')
    job=FireMarshalArtifact(archive=b'workload',json_name='job.json')
    bitstream=FSBitstream('pinned',agfi='agfi-1234',driver_bytes=b'driver')
    config=RunConfig({'target_config':{'profile':False}})
    result=SimJobResult('job',success=True,node_id='node',ip='192.0.2.1',
        outputs={'output/result.csv':b'time\n4.0\n'},
        fpga_status_before_run='AFI 0 agfi-1234 loaded 0 ok 0 0x10212415\n')
    path=write_result_checkpoint(result,job,bitstream,config,tmp_path)
    return Path(path),job,bitstream,config,result


def test_completed_sample_survives_loss_of_the_ray_return_value(tmp_path):
    path,job,bitstream,config,result=sample(tmp_path)
    identity=execution_identity(job,bitstream,config)
    expected=result.outputs;del result
    recovered=read_result_checkpoint(path,identity,'node','192.0.2.1','0x10212415')
    assert recovered.outputs==expected and recovered.success
    assert path.stat().st_mode & 0o077 == 0
    assert len(list(path.parent.rglob('result.csv')))==1


@pytest.mark.parametrize('field',['job_archive_sha256','driver_sha256','runtime_sha256','AGFI','job','execution_id'])
def test_another_execution_cannot_use_a_completed_result(tmp_path,field):
    path,job,bitstream,config,_=sample(tmp_path)
    identity=deepcopy(execution_identity(job,bitstream,config));identity[field]='different'
    with pytest.raises(ValueError,match='identity'):
        read_result_checkpoint(path,identity,'node','192.0.2.1','0x10212415')


def test_identical_inputs_in_independent_repeats_require_their_own_execution_id(tmp_path):
    path,job,bitstream,config,result=sample(tmp_path)
    write_result_checkpoint(result,job,bitstream,config,tmp_path,execution_id='a'*32)
    assert read_result_checkpoint(path,execution_identity(job,bitstream,config,'a'*32),
                                  'node','192.0.2.1','0x10212415').success
    with pytest.raises(ValueError,match='identity'):
        read_result_checkpoint(path,execution_identity(job,bitstream,config,'b'*32),
                               'node','192.0.2.1','0x10212415')


@pytest.mark.parametrize('node,ip,shell',[('other','192.0.2.1','0x10212415'),
    ('node','192.0.2.2','0x10212415'),('node','192.0.2.1','0xdead')])
def test_another_worker_or_shell_is_rejected(tmp_path,node,ip,shell):
    path,job,bitstream,config,_=sample(tmp_path)
    with pytest.raises(ValueError):
        read_result_checkpoint(path,execution_identity(job,bitstream,config),node,ip,shell)


@pytest.mark.parametrize('change',['bytes','missing','symlink'])
def test_changed_outputs_are_not_recovered(tmp_path,change):
    path,job,bitstream,config,_=sample(tmp_path);output=path.parent/'output/result.csv'
    if change=='bytes':output.write_bytes(b'time\n1.0\n')
    else:
        output.unlink()
        if change=='symlink':output.symlink_to(path)
    with pytest.raises(ValueError):
        read_result_checkpoint(path,execution_identity(job,bitstream,config),'node','192.0.2.1','0x10212415')
