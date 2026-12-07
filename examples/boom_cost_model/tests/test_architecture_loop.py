from copy import deepcopy
from dataclasses import dataclass
import json
from pathlib import Path
import threading
from types import SimpleNamespace

import pytest

from examples.boom_cost_model import architecture_loop


def config(tmp_path,target='largeboom-v3'):
    return {'architecture_id':target,'fpga_workers':[{'instance_id':'i-0aaaaaaaaaaaaaaaa'}],
        'iterations':5,'benchmarks':['602.gcc_s','641.leela_s','648.exchange2_s'],
        'repeats':1,'confirm_repeats':3,'worker_lease_directory':str(tmp_path/'leases'),
        'gcc_root':'/gcc','baseline_prefix':'/baseline'}


def test_each_loop_requires_one_explicit_worker_and_no_old_performance(tmp_path):
    c=config(tmp_path);architecture_loop.validate_config(c)
    for extra in [{'fpga_workers':[]},{'fpga_workers':c['fpga_workers']*2},
                  {'prior_runs':['old-megaboom']},{'incumbent_run':'old'},
                  {'iterations':True},{'benchmarks':['657.xz_s']}]:
        with pytest.raises(ValueError):architecture_loop.validate_config({**c,**extra})


def test_expanded_subset_still_rejects_duplicates_unknown_and_multi_job_inputs(tmp_path):
    c=config(tmp_path)
    architecture_loop.validate_config({**c,'benchmarks':['625.x264_s','631.deepsjeng_s','641.leela_s']})
    for value in [['625.x264_s']*2, '625.x264_s', ['657.xz_s'], ['620.omnetpp_s'], [[]], []]:
        with pytest.raises(ValueError):architecture_loop.validate_config({**c,'benchmarks':value})


def seeded_config(tmp_path):
    c=config(tmp_path)
    c['seed_control']={'architecture_id':c['architecture_id'],'compiler_id':'a'*64,
                       'proposal':architecture_loop.source_proposal()}
    c['seed_control']['proposal']['costs']['branch_cost']=6
    return c


def test_restart_control_is_same_architecture_immutable_and_has_no_old_labels(tmp_path):
    c=seeded_config(tmp_path);architecture_loop.validate_config(c)
    p=architecture_loop.prompt(c,[{'reference':123}],{'times':999},True)
    assert p['starting_control_costs']==c['seed_control']['proposal']['costs']
    assert p['study_phase']=='architecture-informed-restart-without-performance-labels'
    assert 'history' not in p and 'original_train_times' not in p
    for changes in [{'architecture_id':'megaboom-v3'}, {'compiler_id':'bad'}, {'old_times':{}}]:
        bad=deepcopy(c);bad['seed_control'].update(changes)
        with pytest.raises(ValueError):architecture_loop.validate_config(bad)
    proposal=architecture_loop.control_proposal(c)
    proposal['costs']['branch_cost']=1
    assert c['seed_control']['proposal']['costs']['branch_cost']==6


def test_restart_control_must_reproduce_pinned_compiler(tmp_path,monkeypatch):
    c=seeded_config(tmp_path)
    monkeypatch.setattr(architecture_loop,'Experiment',lambda *_:SimpleNamespace(affinity={}))
    monkeypatch.setattr(architecture_loop,'compiler_stage',SimpleNamespace(
        options=lambda **_:SimpleNamespace(chia_remote=lambda *_:{'compiler_id':'b'*64,'prefix':'/snapshot'})))
    monkeypatch.setattr(architecture_loop,'get',lambda x:x)
    with pytest.raises(ValueError,match='pinned compiler identity'):
        architecture_loop.prepare(c,tmp_path/'candidate-000',architecture_loop.control_proposal(c))


def test_architecture_only_prompt_contains_no_scores_or_other_target_facts(tmp_path):
    c=config(tmp_path)
    p=architecture_loop.prompt(c,[{'train_times':{'648.exchange2_s':123}}],{'648.exchange2_s':200},True)
    assert 'history' not in p and 'original_train_times' not in p
    assert p['architecture']['decode_width']==3 and p['architecture']['architecture_id']=='largeboom-v3'
    feedback=architecture_loop.prompt(c,[{'index':0,'speedup':1.02}],{'648.exchange2_s':200})
    assert feedback['original_train_times']=={'648.exchange2_s':200}
    assert feedback['history']==[{'index':0,'speedup':1.02}]


def test_proposal_is_scalar_only_and_requires_testable_explanations():
    p=architecture_loop.source_proposal();architecture_loop.validate_proposal(p)
    for extra in [{'policy':{}},{'scheduling':{'issue_rate':8}},{'architecture_id':'megaboom-v3'}]:
        with pytest.raises(ValueError):architecture_loop.validate_proposal({**p,**extra})
    bad=deepcopy(p);bad['costs']['branch_cost']=0
    with pytest.raises(ValueError):architecture_loop.validate_proposal(bad)
    bad=deepcopy(p);bad['falsifier']=''
    with pytest.raises(ValueError):architecture_loop.validate_proposal(bad)


def test_two_controllers_cannot_lease_the_same_physical_worker(tmp_path):
    c=config(tmp_path)
    with architecture_loop.worker_lease(c):
        with pytest.raises(BlockingIOError):
            with architecture_loop.worker_lease(c):
                pytest.fail('second loop must not own the same FPGA')
    with architecture_loop.worker_lease(c):
        pass


@pytest.mark.parametrize('active',[False,True])
@pytest.mark.parametrize('cleared_after',[False,True])
def test_stop_drains_active_hardware_and_never_dispatches_queued_benchmark(tmp_path,monkeypatch,active,cleared_after):
    from examples.boom_cost_model import optimize
    stop=threading.Event()
    if not active:stop.set()
    submitted=[]
    jobs=[SimpleNamespace(json_name=b+'.json') for b in ['602.gcc_s','641.leela_s']]
    worker=dict(instance_id='i-worker',node_id='node',current_ip='192.0.2.1',ssh_alias='worker')
    @dataclass
    class Result:
        node_id:str='node'
        ip:str='192.0.2.1'
        benchmark_name:str='602.gcc_s'
        log:str='complete'
        uartlog:str='complete'
        success:bool=True
        outputs:dict=None
        fpga_status_before_run:str='AFI 0 agfi-0123 loaded 0 ok 0 0x10212415\n'
    def submit(job,*_):
        submitted.append(job.json_name)
        return 'active-ref'
    def finish(ref):
        if ref=='fingerprints':return {Path(j.json_name).stem:{} for j in jobs}
        assert ref=='active-ref'
        stop.set()
        return Result(outputs={})
    ex=object.__new__(optimize.Experiment)
    ex.directory=tmp_path;ex.workers=[worker];ex.stop_event=stop
    ex.hardware={'AGFI':'agfi-0123','shell':'0x10212415'}
    ex.config={'benchmarks':['602.gcc_s','641.leela_s']}
    ex.bitstream=ex.run_config=None
    ex.collect=lambda *_:1.0
    (tmp_path/'config_runtime.yaml').write_text('fixed-runtime')
    monkeypatch.setattr(optimize,'workload_fingerprints',SimpleNamespace(chia_remote=lambda *_:'fingerprints'))
    monkeypatch.setattr(optimize,'fpga_stage',SimpleNamespace(options=lambda **_:SimpleNamespace(chia_remote=submit)))
    monkeypatch.setattr(optimize,'NodeAffinitySchedulingStrategy',lambda *_args,**_kwargs:None)
    monkeypatch.setattr(optimize,'get',finish)
    monkeypatch.setattr(optimize.ray,'wait',lambda refs,**_:([refs[0]],[]))
    after='AFI 0 No AFI cleared 1 ok 0 0x10212415\n' if cleared_after else 'AFI 0 agfi-0123 loaded 0 ok 0 0x10212415\n'
    monkeypatch.setattr(optimize.subprocess,'check_output',lambda *_args,**_kwargs:after)
    workload=SimpleNamespace(json_name='all.json',split=lambda:jobs)
    with pytest.raises(InterruptedError,match='drained'):
        ex.measure_jobs(workload,tmp_path/'train/0','train',0,{})
    assert submitted==(['602.gcc_s.json'] if active else [])
    assert (tmp_path/'train/0/602.gcc_s/measurement.json').exists()==active
    if active:
        record=json.loads((tmp_path/'train/0/602.gcc_s/measurement.json').read_text())
        assert record['hardware_provenance']['after_run']['state']==('cleared' if cleared_after else 'loaded')


@pytest.mark.parametrize('target',['megaboom-v3','largeboom-v3'])
def test_single_target_loop_keeps_feedback_local_and_confirms_before_selection(tmp_path,monkeypatch,target):
    c=config(tmp_path,target);c.update(iterations=3,final_ref=False)
    events=[]
    class Experiment:
        affinity={};hardware={'target':target}
        def __init__(self,cfg,directory):self.config=cfg;self.directory=directory
    def prepare(cfg,directory,proposal=None):
        cost=proposal['costs']['branch_cost'] if proposal else None
        return {'compiler':{'compiler_id':target+str(cost),'prefix':'/snapshot'},
                'proposal':proposal,'code_generation':{'binary':str(cost)},'workload':None}
    def request(cfg,root,index,history=(),baseline=None):
        if index==1:
            assert not history and baseline is None and not events
        else:
            assert baseline and all(h['architecture_id']==target for h in history)
        p=architecture_loop.source_proposal();p['costs']['branch_cost']=index+8
        return p
    def measure(ex,item,label,repeats=1,stop=None):
        events.append((label,repeats))
        p=item['proposal'];value=100 if p is None else 95 if p['costs']['branch_cost']==3 else 90
        return {'times':{b:value for b in c['benchmarks']},'raw_times':{b:[value]*repeats for b in c['benchmarks']}}
    monkeypatch.setattr(architecture_loop,'Experiment',Experiment)
    monkeypatch.setattr(architecture_loop,'prepare',prepare)
    monkeypatch.setattr(architecture_loop,'request_proposal',request)
    monkeypatch.setattr(architecture_loop,'measure',measure)
    monkeypatch.setattr(architecture_loop,'verified_workers',lambda *_:[{'instance_id':'worker'}])
    monkeypatch.setattr(architecture_loop,'compiler_stage',SimpleNamespace(options=lambda **_:SimpleNamespace(chia_remote=lambda *_:{})))
    monkeypatch.setattr(architecture_loop,'get',lambda value:value)
    monkeypatch.setattr(architecture_loop.signal,'signal',lambda *_:None)
    directory=tmp_path/'run'
    architecture_loop.run(c,directory)
    r=json.loads((directory/'result.json').read_text())
    assert r['complete'] and not r['baseline_retained'] and r['train_confirmation_checked']
    assert r['architecture_id']==target and len(r['history'])==3
    assert events[-2:]==[('confirm-original',3),('confirm-selected',3)]
    assert not r['reference_checked']
