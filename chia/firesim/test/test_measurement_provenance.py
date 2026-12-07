"""Hardware identity belongs between setup and execution, before cleanup."""

from types import SimpleNamespace

import pytest

from chia.firesim import manager_node


@pytest.mark.parametrize('status,rc,valid',[
    ('AFI 0 agfi-0123 loaded 0 ok 0 0x10212415\n',0,True),
    ('AFI 0 agfi-9999 loaded 0 ok 0 0x10212415\n',0,False),
    ('AFI 0 No AFI cleared 1 ok 0 0x10212415\n',0,False),
    ('',1,False)])
def test_manager_checks_image_after_setup_and_blocks_wrong_image_before_workload(monkeypatch,tmp_path,status,rc,valid):
    monkeypatch.setattr(manager_node,'DEPLOY_DIR',str(tmp_path))
    monkeypatch.setattr(manager_node.shutil,'disk_usage',lambda *_:SimpleNamespace(free=10*1024**3))
    monkeypatch.setattr(manager_node,'_compact_staged_images',lambda *_:0)
    monkeypatch.setattr(manager_node,'stage_workload',lambda *_:'job')
    for name in ['render_runtime_config','render_hwdb','report']:
        monkeypatch.setattr(manager_node,name,lambda *_args,**_kwargs:None)
    phases=[]
    def fire(task):
        phases.append(task)
        return (rc,status) if task=='describe-local-image' else (0,'complete')
    node=manager_node.FireSimManagerNode.__new__(manager_node.FireSimManagerNode)
    node.logger=SimpleNamespace(info=lambda *_:None)
    node._firesim=fire;node._collect=lambda *_:{}
    if valid:
        result=node._run('host',None,SimpleNamespace(agfi='agfi-0123'),None)
        assert result.success and result.fpga_status_before_run==status
        assert phases==['infrasetup','describe-local-image','runworkload']
    else:
        with pytest.raises((ValueError,RuntimeError)):
            node._run('host',None,SimpleNamespace(agfi='agfi-0123'),None)
        assert phases==['infrasetup','describe-local-image']
