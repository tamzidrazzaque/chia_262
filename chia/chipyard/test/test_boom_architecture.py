from copy import deepcopy
from types import SimpleNamespace

import pytest

from chia.chipyard import boom_architecture, boom_model


def hardware(name):
    d=boom_architecture.descriptor(name)
    return dict(AGFI=d['agfi'],AFI=d['afi'],shell='0x10212415',matching_source_verified=True,
        Chipyard_revision=boom_architecture.CHIPYARD_REVISION,
        FireSim_revision=boom_architecture.FIRESIM_REVISION,
        quintuplet='f2-firesim-FireSim-WithDefaultFireSimBridges_WithFireSimTestChipConfigTweaks_chipyard.'
                   +d['config']+'-'+boom_architecture.PLATFORM)


@pytest.mark.parametrize('drift',[None,'quintuplet','revision','description'])
def test_live_image_provenance_must_match_before_any_ssh_or_hardware_action(monkeypatch,drift):
    from examples.boom_cost_model import optimize
    h=hardware('largeboom-v3');policy={'IpPermissions':[],'IpPermissionsEgress':[]}
    c=dict(architecture_id='largeboom-v3',aws_account='123',iam_user='operator',
        instance_id='i-existing',security_group_ids=['sg-approved'],
        approved_network_policy={'sg-approved':policy},ssh_alias='worker')
    description='firesim-deployquintuplet:'+h['quintuplet']+',firesim-commit:'+h['FireSim_revision']
    if drift=='quintuplet':description=description.replace('LargeBoomV3Config','MegaBoomV3Config')
    if drift=='revision':description=description.replace(h['FireSim_revision'],'wrong')
    if drift=='description':description=''
    def aws(config,*args):
        if args[:2]==('sts','get-caller-identity'):
            return {'Arn':'arn:aws:iam::123:user/operator'}
        if args[:2]==('ec2','describe-instances'):
            return {'Reservations':[{'Instances':[{'State':{'Name':'running'},'InstanceType':'f2.6xlarge',
                'PublicIpAddress':'192.0.2.1','SecurityGroups':[{'GroupId':'sg-approved'}]}]}]}
        if args[:2]==('ec2','describe-security-groups'):
            return {'SecurityGroups':[{'GroupId':'sg-approved',**policy}]}
        if args[:2]==('ec2','describe-fpga-images'):
            return {'FpgaImages':[{'FpgaImageId':h['AFI'],'State':{'Code':'available'},'Description':description}]}
        raise AssertionError(args)
    ssh=[]
    def ssh_config(*args,**kwargs):
        ssh.append(args)
        return 'hostname 192.0.2.1\n'
    monkeypatch.setattr(optimize,'aws',aws)
    monkeypatch.setattr(optimize.subprocess,'check_output',ssh_config)
    monkeypatch.setattr(optimize.subprocess,'run',lambda *a,**kw:SimpleNamespace(stdout='gatewayports no\n0x10212415\n'))
    if drift:
        with pytest.raises(ValueError,match='provenance'):optimize.hardware_preflight(c,h)
        assert not ssh
    else:
        assert optimize.hardware_preflight(c,h)['current_ip']=='192.0.2.1'
        assert len(ssh)==1


def test_registered_cores_have_real_resource_differences():
    mega=boom_architecture.descriptor('megaboom-v3');large=boom_architecture.descriptor('largeboom-v3')
    assert (mega['decode_width'],mega['rob_entries'],mega['mem_issue_width']) == (4,128,2)
    assert (large['decode_width'],large['rob_entries'],large['mem_issue_width']) == (3,96,1)
    mega['decode_width']=99
    assert boom_architecture.descriptor('megaboom-v3')['decode_width']==4
    for value in [None,'rocket','unknown',True]:
        with pytest.raises(ValueError):boom_architecture.descriptor(value)


@pytest.mark.parametrize('target',['megaboom-v3','largeboom-v3'])
def test_target_manifest_cannot_be_relabelled(target):
    h=hardware(target)
    assert boom_architecture.validate_hardware(target,h)['architecture_id']==target
    for key in ['AGFI','AFI','quintuplet','shell','Chipyard_revision','FireSim_revision','matching_source_verified']:
        changed=deepcopy(h);changed[key]='wrong'
        with pytest.raises(ValueError,match='registered'):boom_architecture.validate_hardware(target,changed)
    other='largeboom-v3' if target=='megaboom-v3' else 'megaboom-v3'
    with pytest.raises(ValueError):boom_architecture.validate_hardware(other,h)


def test_large_scheduler_uses_its_own_widths_and_historical_default_is_unchanged():
    old=boom_model.scheduling_description()
    assert old==boom_model.scheduling_description(None)
    large=boom_model.scheduling_description('largeboom-v3')
    mega=boom_model.scheduling_description('megaboom-v3')
    assert 'boom_alu3' not in large and 'boom_mem1' not in large and 'boom_fp1' not in large
    assert all(n in large for n in ['boom_alu2','boom_mem0','boom_fp0'])
    assert all(n in mega for n in ['boom_alu3','boom_mem1','boom_fp1'])
    assert 'boom_imul" 3' in large and 'boom_imul" 3' in mega
