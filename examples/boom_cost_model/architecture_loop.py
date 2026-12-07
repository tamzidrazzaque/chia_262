"""One registered BOOM architecture, one exclusive FPGA, bounded GCC/SPEC feedback.

The initial LLM proposal has architecture facts but no training scores. Later
proposals receive only this target's train evidence. Generic policies stay fixed.
"""

import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from copy import deepcopy
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import signal
import sys
import threading
import time
import traceback

import ray

from chia.base.ChiaFunction import get
from chia.chipyard import boom_architecture, boom_model, cost_model
from chia.chipyard.spec_validation import relative_speedup
from chia.chipyard.state_def import FireMarshalArtifact
from chia.chipyard.storage_guard import result_write_reserve
from chia.cluster.loopback import require_guard, driver_options
from examples.boom_cost_model import pressure_proposals
from examples.boom_cost_model.focused_campaign import CampaignStopped, code_identity, measure
from examples.boom_cost_model.optimize import (Experiment, save, verified_workers, CandidateRejected,
                                              SINGLE_JOB_BENCHMARKS)
from examples.boom_cost_model.tasks import compiler_stage, workload_fingerprints

BENCHMARKS = SINGLE_JOB_BENCHMARKS


@contextmanager
def worker_lease(config):
    directory=Path(config['worker_lease_directory']);directory.mkdir(parents=True,exist_ok=True)
    with (directory/(config['fpga_workers'][0]['instance_id']+'.lock')).open('w') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        yield


def validate_config(config):
    boom_architecture.descriptor(config['architecture_id'])
    workers = config.get('fpga_workers', [])
    if len(workers) != 1 or not re.fullmatch(r'i-[0-9a-f]{8,17}', workers[0].get('instance_id', '')):
        raise ValueError('each architecture loop requires exactly one explicit FPGA worker')
    benchmarks = config.get('benchmarks')
    if not isinstance(benchmarks, list) or not benchmarks or any(not isinstance(b, str) for b in benchmarks) or \
            len(set(benchmarks)) != len(benchmarks) or set(benchmarks) - BENCHMARKS:
        raise ValueError('select distinct supported single-job SPEC workloads; each compiler still requires QEMU/native qualification')
    if type(config.get('iterations')) is not int or not 2 <= config['iterations'] <= 12:
        raise ValueError('iterations must be2..12, including the source-derived control')
    if config.get('prior_runs') or config.get('incumbent_run'):
        raise ValueError('fresh architecture study cannot import old target performance labels')
    seed = config.get('seed_control')
    if seed is not None:
        if not isinstance(seed, dict) or seed.keys() != {'architecture_id', 'compiler_id', 'proposal'} or \
                seed['architecture_id'] != config['architecture_id'] or \
                not isinstance(seed['compiler_id'], str) or not re.fullmatch(r'[0-9a-f]{64}', seed['compiler_id']):
            raise ValueError('seed control requires this architecture, an immutable compiler ID and a scalar proposal')
        validate_proposal(seed['proposal'])
    if config.get('repeats') != 1 or config.get('confirm_repeats') != 3:
        raise ValueError('screen once and retain three confirmation keys')
    if not Path(config['worker_lease_directory']).is_absolute():
        raise ValueError('worker lease directory must be absolute')
    return config


def validate_proposal(value):
    fields = {'costs', 'rationale', 'expected_code_change', 'falsifier'}
    if not isinstance(value, dict) or value.keys() != fields:
        raise ValueError('proposal requires exactly costs, rationale, expected_code_change and falsifier')
    cost_model.validate_costs(value['costs'])
    if any(not isinstance(value[k], str) or not 1 <= len(value[k]) <= 8000 for k in fields - {'costs'}):
        raise ValueError('proposal explanations must be nonempty bounded text')
    return value


def prompt(config, history=(), baseline=None, architecture_only=False):
    result = {'goal':'Improve the fixed SPEC training-subset geometric mean on this BOOM architecture.',
        'study_phase':'architecture-only' if architecture_only else 'same-architecture-train-feedback',
        'architecture':boom_architecture.descriptor(config['architecture_id']),
        'benchmarks':config['benchmarks'], 'source_derived_costs':boom_model.SOURCE_SEED_COSTS,
        'original_gcc_costs':cost_model.BASE_COSTS,
        'constraints':('Only the eight complete scalar cost fields may change; integers1..64. '
            'The architecture-specific pooled DFA and issue width stay fixed across these proposals. '
            'Generic scheduling-pressure, IRA, unrolling/inlining and all other policies stay at original defaults. '
            'Keep GCC source, flags, ISA/ABI, libraries and hardware fixed. No source patches, commands, tools, '
            'benchmark/function special cases or ISA changes. Source capacities are not measured occupancy. '
            'Cost heuristics are not literal cycle latencies. Reference inputs/results are held out. '
            'Choose an untested complete profile; explain expected generated-code changes and counterevidence.'),
        'response_format':{'costs':cost_model.BASE_COSTS,'rationale':'explain architecture-based choices',
                           'expected_code_change':'specific code-generation hypothesis','falsifier':'what rejects the benefit'}}
    if config.get('seed_control'):
        result['starting_control_costs'] = config['seed_control']['proposal']['costs']
        if architecture_only:
            result['study_phase'] = 'architecture-informed-restart-without-performance-labels'
    if not architecture_only:
        result.update(original_train_times=baseline, history=list(history))
    return result


def request_proposal(config, root, index, history=(), baseline=None):
    directory = root/'claude'/f'proposal-{index:03d}'
    context = prompt(config, history, baseline, architecture_only=index == 1)
    saved = directory/'validated-proposal.json'
    if saved.exists():
        if json.loads((directory/'context.json').read_text()) != context:
            raise ValueError('saved model context differs; preserve run and use a new directory')
        return validate_proposal(json.loads(saved.read_text()))
    save(directory/'context.json', context)
    for attempt in range(3):
        try:
            value = pressure_proposals.request_json(config, context, directory/f'attempt-{attempt}', validate_proposal)
            save(saved, value)
            return value
        except (ValueError, TypeError) as exc:
            context['previous_validation_error'] = str(exc)
    raise ValueError('three invalid architecture proposals; inspect before continuing')


def source_proposal():
    return {'costs':deepcopy(boom_model.SOURCE_SEED_COSTS),
        'rationale':'Deterministic source-derived control; not an LLM proposal.',
        'expected_code_change':'Use the registered issue widths and pooled resource model with source-seeded scalar costs.',
        'falsifier':'Unchanged application code or slower correct hardware time rejects an application benefit.'}


def control_proposal(config):
    """Use a pinned same-target table without importing its old performance labels."""
    return deepcopy(config['seed_control']['proposal']) if config.get('seed_control') else source_proposal()


def prepare(config, directory, proposal=None):
    ex = Experiment(config, directory)
    if proposal is None:
        actual = get(compiler_stage.options(**ex.affinity).chia_remote(config['gcc_root'],config['baseline_prefix']))
        if actual['drivers']['gcc']['sha256'] != cost_model.BASELINE_GCC_SHA256:
            raise ValueError('original compiler changed')
        identity = {'compiler_id':cost_model.BASELINE_GCC_SHA256,'prefix':config['baseline_prefix']}
    else:
        validate_proposal(proposal)
        actual = get(compiler_stage.options(**ex.affinity).chia_remote(config['gcc_root'],config['baseline_prefix'],
            proposal['costs'],None,'boom',None,None,config['architecture_id']))
        identity = {'compiler_id':actual['compiler_id'],'prefix':actual['prefix']}
        if directory.name == 'candidate-000' and config.get('seed_control') and \
                identity['compiler_id'] != config['seed_control']['compiler_id']:
            raise ValueError('restarted control does not reproduce its pinned compiler identity')
        save(directory/'proposal.json',proposal)
    compiler_file=directory/'compiler.json'
    if compiler_file.exists():
        old=json.loads(compiler_file.read_text())
        if old.get('compiler_id') and old['compiler_id'] != actual.get('compiler_id'):
            raise ValueError('compiler identity changed within an invoked preparation')
    save(compiler_file,actual)
    record_file=directory/'prepared.json'
    if record_file.exists():
        record=json.loads(record_file.read_text());archive=(directory/'train/workload.tar.gz').read_bytes()
        if record['compiler'] != identity or record['archive_sha256'] != hashlib.sha256(archive).hexdigest():
            raise ValueError('prepared compiler or archive changed')
        outputs=list((directory/'qemu/test/0').glob('*/collected'))
        if len(outputs) != len(config['benchmarks']):
            raise ValueError('prepared test output set incomplete')
        for path in outputs:
            files={str(p.relative_to(path)):p.read_bytes() for p in path.rglob('*') if p.is_file()}
            ex.collect(files,path.parent,'test',True)
        workload=FireMarshalArtifact(archive=archive,json_name=record['descriptor'])
    else:
        ex.evaluate(identity,'test','qemu',qemu=True)
        workload=ex.workload(identity,'train',directory/'train')
    codes=code_identity(get(workload_fingerprints.chia_remote(workload.json_name)))
    record={'compiler':identity,'descriptor':workload.json_name,
        'archive_sha256':hashlib.sha256(workload.archive).hexdigest(),'code_generation':codes,
        'architecture_id':config['architecture_id']}
    save(record_file,record)
    return {**record,'workload':workload,'proposal':proposal}


def run(config, root, prepare_only=False):
    validate_config(config)
    root.mkdir(parents=True,exist_ok=True)
    for name,value in [('config.json',config),('architecture.json',boom_architecture.descriptor(config['architecture_id']))]:
        path=root/name
        if path.exists() and json.loads(path.read_text()) != value:
            raise ValueError('immutable configuration/architecture changed; use a new run')
        save(path,value)
    if (root/'result.json').exists():
        return
    stop=threading.Event()
    def request_stop(*_):stop.set()
    signal.signal(signal.SIGINT,request_stop);signal.signal(signal.SIGTERM,request_stop)
    stop_paths=[root/'STOP',*[Path(p) for p in config.get('external_stop_controls',[])]]
    def observe_stop_files():
        while not stop.wait(1):
            if any(p.exists() for p in stop_paths):
                stop.set()
    threading.Thread(target=observe_stop_files,daemon=True).start()
    def check_stop():
        if stop.is_set() or (root/'STOP').exists():
            stop.set();raise InterruptedError('stop requested; owned work drained')
    state={'architecture_id':config['architecture_id'],'history':[],'phase':'preflight','updated_at':time.time()}
    def publish(phase,**values):
        state.update(phase=phase,updated_at=time.time(),**values);save(root/'progress.json',state)
        print(json.dumps({'phase':phase,**values}),flush=True)
    ex=Experiment(config,root)
    ex.stop_event=stop
    # Inspect/rebuild the unchanged compiler before accepting a new model.
    rebuilt=get(compiler_stage.options(**ex.affinity).chia_remote(config['gcc_root'],config['baseline_prefix'],cost_model.BASE_COSTS))
    save(root/'unmodified-rebuild.json',rebuilt)
    publish('architecture-informed-proposal' if config.get('seed_control') else 'architecture-only-proposal')
    first=request_proposal(config,root,1)
    publish('baseline-test-and-images')
    baseline=prepare(config,root/'baseline-prepared')
    check_stop()
    if prepare_only:
        prepared=[]
        for index,proposal in [(0,control_proposal(config)),(1,first)]:
            check_stop()
            prepared.append(prepare(config,root/f'candidate-{index:03d}',proposal))
        check_stop()
        save(root/'readiness.json',{'prepared_only':True,'FPGA_executed':False,
            'compilers':[p['compiler'] for p in prepared]})
        publish('prepared')
        return
    ex.workers=verified_workers(config,ex.hardware)
    save(root/'workers.json',ex.workers)
    proposals={0:control_proposal(config),1:first}
    history=state['history'];seen_costs=set();seen_code=[baseline['code_generation']]
    best=None;best_score=1.0
    with ThreadPoolExecutor(max_workers=1) as pool:
        futures={i:pool.submit(prepare,config,root/f'candidate-{i:03d}',p) for i,p in proposals.items()}
        publish('baseline-train',worker=config['fpga_workers'][0]['instance_id'])
        baseline_result=measure(ex,baseline,'original-baseline',repeats=1,stop=stop)
        save(root/'baseline-train.json',baseline_result)
        check_stop()
        for index in range(config['iterations']):
            check_stop()
            if index not in proposals:
                publish('train-feedback-proposal',index=index)
                proposals[index]=request_proposal(config,root,index,history,baseline_result['times'])
                futures[index]=pool.submit(prepare,config,root/f'candidate-{index:03d}',proposals[index])
            p=proposals[index];key=json.dumps(p['costs'],sort_keys=True)
            row={'index':index,'proposal':p,'success':False,'architecture_id':config['architecture_id'],
                'proposal_source':('previous-train-selected-control' if config.get('seed_control') else 'source-derived-seed')
                    if index==0 else ('architecture-informed-restart-llm' if config.get('seed_control') else 'architecture-only-llm')
                    if index==1 else 'train-feedback-llm'}
            try:
                publish('candidate-preparation',index=index)
                item=futures[index].result();check_stop();row['compiler']=item['compiler']
                if key in seen_costs or item['code_generation'] in seen_code:
                    row['skipped']='duplicate costs or exact application executable bytes; no new hardware timing'
                else:
                    publish('candidate-train',index=index)
                    result=measure(ex,item,f'candidate-{index:03d}-f2',repeats=1,stop=stop)
                    score=relative_speedup(baseline_result['times'],result['times'])
                    row.update(success=True,train_times=result['times'],speedup=score,worker_index=0,
                               instance_id=config['fpga_workers'][0]['instance_id'])
                    if score>best_score:best,best_score=(row,item),score
                seen_costs.add(key);seen_code.append(item['code_generation'])
            except CandidateRejected as exc:
                row['failure']=str(exc)
            history.append(row);save(root/f'candidate-{index:03d}.json',row);publish('candidate-recorded',index=index)
        check_stop()
    selected=baseline['compiler'];confirmed=False;confirmation={};reference={}
    if best and best_score >= 1+config.get('min_improvement',.01):
        publish('train-confirmation')
        control=measure(ex,baseline,'confirm-original',repeats=3,stop=stop)
        winner=measure(ex,best[1],'confirm-selected',repeats=3,stop=stop)
        confirmation={'original':control,'selected':winner,'speedup':relative_speedup(control['times'],winner['times'])}
        confirmed=confirmation['speedup'] >= 1+config.get('min_improvement',.01)
        if confirmed:
            selected=best[1]['compiler']
            if config.get('final_ref',True):
                publish('heldout-reference')
                check_stop();reference['original']=ex.evaluate(baseline['compiler'],'ref','reference-original')
                check_stop();reference['selected']=ex.evaluate(selected,'ref','reference-selected')
                reference['speedup']=relative_speedup(reference['original']['times'],reference['selected']['times'])
    result={'complete':True,'architecture_id':config['architecture_id'],'benchmarks':config['benchmarks'],
        'history':history,'baseline_retained':not confirmed,'selected_compiler':selected,
        'selected_train_proposal':best[0] if confirmed else None,'train_confirmation_checked':bool(confirmation),
        'confirmed_train_speedup':confirmation.get('speedup'),'confirmation':confirmation,
        'reference_checked':bool(reference),'reference':reference,'SPEC_reportable_score':False,
        'interpretation':'Single-architecture SPEC subset research estimate. No cross-architecture labels or cached independent samples.'}
    save(root/'result.json',result);publish('complete',selected_compiler=selected,confirmed=confirmed)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config',type=Path,required=True);parser.add_argument('--run-dir',type=Path,required=True)
    parser.add_argument('--prepare-only',action='store_true');args=parser.parse_args()
    os.umask(0o077)
    config=validate_config(json.loads(args.config.read_text()))
    args.run_dir.mkdir(parents=True,exist_ok=True)
    with (args.run_dir/'controller.lock').open('w') as lock, worker_lease(config), result_write_reserve(args.run_dir):
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        require_guard();ray.init(**driver_options(os.environ['RAY_ADDRESS']))
        try:run(config,args.run_dir,args.prepare_only)
        except Exception as exc:
            stopped=isinstance(exc,(InterruptedError,CampaignStopped)) or (args.run_dir/'STOP').exists()
            save(args.run_dir/('stopped.json' if stopped else 'failure.json'),{'at':time.time(),'traceback':traceback.format_exc(),'inspect_driver_before_retry':not stopped})
            if not stopped:raise
        finally:ray.shutdown()


if __name__=='__main__':main()
