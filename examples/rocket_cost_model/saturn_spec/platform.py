"""Read-only acceptance/preflight checks for the platform accepted at f8a923f."""

import json
import re
from pathlib import Path
import subprocess
import time

from .bundle import AGFI, DRIVER_SHA, QUINTUPLET, digest, read_json, sha
from .source_status import retained_generic_workload_ids

SDK = '80b34d3c25aff03353c0b4f2d304bb6067a5011d'
RECORDS = {'saturn-driver-acceptance.json': '4da1edcc654b58822e470a2b952ff0e0c35b8923dcbacf3d00feac0c7f960f3a',
           'saturn-hardware-gate.json': 'e5ea00069faa5602aab13d82cd55d5e071c5e5b5e8b3cb0dbb156670b10a693a'}
PINS = {'.': '19a07f6b8d4d1db81f5561d9aeceb2cdc43407fe', 'sims/firesim': 'b7927ea504c501194eaec3e993c415f2270170f8',
        'generators/saturn': 'dfe75de2a8868d51d42c20612821431a9fcf645e',
        'generators/rocket-chip': '55bcad0f59436de98ea510334121de8546b9e9d7',
        'sims/firesim/platforms/f2/aws-fpga-firesim-f2': SDK}
ARTIFACTS = {'driver', 'driver_bundle', 'base_rootfs', 'base_bootbinary', 'linux_config',
             'busybox_config', 'native_manager_adapter', 'rvv_probe', 'runtime_template', 'readelf', 'objdump'}
SPEC_WORKLOAD_ALLOWLIST = Path(__file__).with_name('spec_workload_allowlist.json')
SPEC_WORKLOAD_ALLOWLIST_SHA256 = 'f38f73a79ea6ce7027cc4444ede6a9c835f7b7122047598f1e1cbedc53619759'
APPLICATION_STAGE_ALLOWLIST = Path(__file__).with_name('application_stage_allowlist_20261204.json')
APPLICATION_STAGE_ALLOWLIST_SHA256 = '11f4fa990505a1eb375b89a3d2428aca9916d7595c8b596c0bc4b7333bea334a'


def _spec_workload_names():
    if SPEC_WORKLOAD_ALLOWLIST.is_symlink() or sha(SPEC_WORKLOAD_ALLOWLIST) != SPEC_WORKLOAD_ALLOWLIST_SHA256:
        raise ValueError('generated SPEC workload allowlist changed')
    document = read_json(SPEC_WORKLOAD_ALLOWLIST)
    names = document.get('workload_ids')
    if (document.get('schema') != 'saturn-spec-generated-workload-allowlist-v1'
            or document.get('source_revision') != '77f6839eda4767479de0d89b369a12cc8b911857'
            or not isinstance(names, list) or len(names) != 234
            or names != sorted(set(names))
            or any(not isinstance(name, str)
                   or not re.fullmatch(r'saturn-spec-[0-9a-f]{24}', name) for name in names)):
        raise ValueError('generated SPEC workload allowlist is malformed')
    return set(names) | _application_stage_names()


def _application_stage_names():
    if (APPLICATION_STAGE_ALLOWLIST.is_symlink()
            or sha(APPLICATION_STAGE_ALLOWLIST) != APPLICATION_STAGE_ALLOWLIST_SHA256):
        raise ValueError('application stage allowlist changed')
    document = read_json(APPLICATION_STAGE_ALLOWLIST)
    entries = document.get('entries')
    required = {'workload_id', 'image_id', 'plan_sha256', 'manifest_sha256', 'elf_sha256',
                'application', 'benchmark', 'compiler_role', 'worker_label', 'cycle_protocol'}
    if (document.get('schema') != 'saturn-spec-application-stage-allowlist-v2'
            or document.get('source_revision') != '426e5c0d8'
            or document.get('cycle_protocols') != [
                'riscv-rdcycle-process-v1', 'riscv-rdcycle-process-v2']
            or not isinstance(entries, list) or len(entries) != 9):
        raise ValueError('application stage allowlist is malformed')
    names = []
    for entry in entries:
        if not isinstance(entry, dict) or set(entry) != required:
            raise ValueError('application stage allowlist entry is malformed')
        name = entry['workload_id']
        if (not isinstance(name, str) or not re.fullmatch(r'saturn-spec-[0-9a-f]{24}', name)
                or not isinstance(entry['image_id'], str)
                or not re.fullmatch(r'[0-9a-f]{64}', entry['image_id'])
                or not entry['image_id'].startswith(name.removeprefix('saturn-spec-'))
                or any(not isinstance(entry[key], str) or not re.fullmatch(r'[0-9a-f]{64}', entry[key])
                       for key in ('plan_sha256', 'manifest_sha256', 'elf_sha256'))
                or (entry['application'], entry['benchmark']) not in
                   {('mcf', '605.mcf_s'), ('nab', '644.nab_s')}
                or entry['compiler_role'] not in ('2-generic-vector', '3-numeric-only', '3-saturn-aware')
                or entry['worker_label'] not in ('worker1', 'worker2')
                or entry['cycle_protocol'] not in document['cycle_protocols']):
            raise ValueError('application stage allowlist entry is invalid')
        names.append(name)
    if names != sorted(set(names)):
        raise ValueError('application workload IDs must be unique and sorted')
    return set(names)


def validate_source_status(status, source, allowed_workload=None):
    if allowed_workload is None:
        allowed_workloads = set()
    elif isinstance(allowed_workload, str):
        allowed_workloads = {allowed_workload}
    elif isinstance(allowed_workload, (tuple, list, set, frozenset)):
        allowed_workloads = set(allowed_workload)
    else:
        raise ValueError('invalid admitted generic workload names')
    if any(not isinstance(name, str) or not re.fullmatch(
            r'saturn-(?:generic-c|spec)-[0-9a-f]{24}', name) for name in allowed_workloads):
        raise ValueError('invalid admitted generic workload name')
    spec_workloads = _spec_workload_names() | {
        name for name in allowed_workloads if name.startswith('saturn-spec-')}
    # Generic-C descriptors are retained by the common FireSim source roots.
    # Admit only the exact reviewed descriptor/README paths; the current stage
    # still has to be supplied explicitly by the caller.
    generic_workloads = retained_generic_workload_ids() | {
        name for name in allowed_workloads if name.startswith('saturn-generic-c-')}
    for line in status.splitlines():
        # Only the exact manager-observed SPEC generated IDs and exact current
        # stage IDs may contribute their descriptor and FireMarshal README.
        if (source == 'sims/firesim' and line.startswith('?? ') and any(
                re.fullmatch(r'deploy/workloads/' + re.escape(name) + r'(?:\.json|/README)', line[3:])
                for name in spec_workloads)):
            continue
        if (source == 'sims/firesim' and generic_workloads
                and line.startswith('?? ')
                and any(re.fullmatch(r'deploy/workloads/' + re.escape(name) + r'(?:\.json|/README)',
                                     line[3:]) for name in generic_workloads)):
            continue
        raise ValueError('hardware source pin/status changed')


def verify_platform(path, allowed_workload=None):
    site = read_json(path)
    records = Path(__file__).parents[1]
    for name, expected in RECORDS.items():
        if sha(records / name) != expected:
            raise ValueError('accepted platform receipt changed')
    gate = read_json(records / 'saturn-hardware-gate.json')
    for name in ('readelf', 'objdump'):
        if site[name] != site['artifacts'][name]['path']:
            raise ValueError('audit tool identity differs')
    if set(site['artifacts']) != ARTIFACTS:
        raise ValueError('incomplete platform artifact lock')
    for entry in site['artifacts'].values():
        p = Path(entry['path'])
        if not p.is_absolute() or p.is_symlink() or sha(p) != digest(entry['sha256']):
            raise ValueError('platform artifact changed')
    if site['artifacts']['driver']['sha256'] != DRIVER_SHA \
            or site['artifacts']['base_bootbinary']['sha256'] != gate['software_sha256']['linux_bootbinary'] \
            or site['artifacts']['rvv_probe']['sha256'] != gate['guest_binary_sha256']:
        raise ValueError('platform is not the accepted Saturn driver/base/probe')
    if site['artifacts']['native_manager_adapter']['sha256'] != '432b65c8cb23ab9767cded104c62ceab0305cf9abfbee4aec1430899348461e7':
        raise ValueError('native adapter differs from the hardware-tested adapter; scalar adapters forbidden')
    driver = read_json(records / 'saturn-driver-acceptance.json')
    if site['artifacts']['driver_bundle']['sha256'] != driver['driver_bundle_sha256']:
        raise ValueError('driver bundle differs from accepted bundle')
    linux = Path(site['artifacts']['linux_config']['path']).read_text()
    busybox = Path(site['artifacts']['busybox_config']['path']).read_text()
    if 'CONFIG_RISCV_ISA_V=y\n' not in linux or 'CONFIG_RISCV_ISA_V_DEFAULT_ENABLE=y\n' not in linux:
        raise ValueError('Linux base lacks default userspace V support')
    for option in ('TIME', 'SHA256SUM', 'CMP'):
        if 'CONFIG_' + option + '=y\n' not in busybox:
            raise ValueError('Linux base lacks required BusyBox ' + option)
    for relative, expected in PINS.items():
        source = Path(site['chipyard_root']) / relative
        actual = subprocess.check_output(['git', '-C', str(source), 'rev-parse', 'HEAD'], text=True).strip()
        status = subprocess.check_output(['git', '-C', str(source), 'status', '--porcelain',
                                          '--untracked-files=all', '--ignore-submodules=untracked'], text=True)
        if actual != expected:
            raise ValueError('hardware source pin/status changed')
        validate_source_status(status, relative, allowed_workload)
    return site


# Executed over existing strict SSH, under the same worker lock as the gate.
REMOTE_CHECK = r'''
import hashlib,json,os,shutil,subprocess,sys,urllib.request
expected=json.loads(sys.argv[1])
free=shutil.disk_usage('/home/ubuntu').free
if free < expected.get('required_free_bytes',0):
    raise RuntimeError('insufficient worker space for the admitted image')
def run(*args): return subprocess.check_output(args,text=True).strip()
if subprocess.run(['pgrep','-x','FireSim-f2'],stdout=subprocess.DEVNULL).returncode == 0:
    raise RuntimeError('worker has an active FPGA driver')
screens=subprocess.run(['screen','-ls'],capture_output=True,text=True)
if 'fsim' in screens.stdout:
    raise RuntimeError('worker has a simulation screen')
if run('git','-C','/home/ubuntu/aws-fpga','rev-parse','HEAD') != expected['sdk']:
    raise RuntimeError('worker SDK differs')
imds='http://169.254.169.254/latest'
token=urllib.request.urlopen(urllib.request.Request(imds+'/api/token',method='PUT',headers={'X-aws-ec2-metadata-token-ttl-seconds':'60'}),timeout=5).read().decode()
instance=urllib.request.urlopen(urllib.request.Request(imds+'/meta-data/instance-id',headers={'X-aws-ec2-metadata-token':token}),timeout=5).read().decode()
if instance != expected['instance']:
    raise RuntimeError('wrong physical worker')
slot=run('sudo','-n','fpga-describe-local-image','-S','0','-H')
if not {expected['agfi'],'loaded','0x10212415'}.issubset(set(slot.split())):
    raise RuntimeError('wrong loaded image/shell')
for name,digest in expected.get('images',{}).items():
    if '/' in name or name in ('.','..'):
        raise RuntimeError('unsafe worker image filename')
    h=hashlib.sha256()
    with open('/home/ubuntu/sim_slot_0/'+name,'rb') as f:
        for block in iter(lambda:f.read(8*1024*1024),b''): h.update(block)
    if h.hexdigest()!=digest:
        raise RuntimeError('stale worker image')
path='/home/ubuntu/sim_slot_0/FireSim-f2'
if hashlib.sha256(open(path,'rb').read()).hexdigest() != expected['driver']:
    raise RuntimeError('deployed driver differs')
ldd=subprocess.run(['ldd',path],env={**os.environ,'LD_LIBRARY_PATH':'/home/ubuntu/sim_slot_0'},capture_output=True,text=True,check=True).stdout
if 'not found' in ldd:
    raise RuntimeError('missing worker driver dependency')
print(json.dumps({'idle':True,'instance_id':instance,'agfi':expected['agfi'],'driver_sha256':expected['driver'],'shell':'0x10212415','sdk':expected['sdk'],'free_bytes':free}))
'''


def preflight(platform_path, allowed_workload=None):
    site = verify_platform(platform_path, allowed_workload=allowed_workload)
    # No provision/clear/load/build/run command is present in this preflight.
    import shlex
    expected = json.dumps({'sdk': SDK, 'instance': site['worker_id'], 'agfi': AGFI, 'driver': DRIVER_SHA})
    remote = 'flock -n /home/ubuntu/rocket-runtime.lock python3 - ' + shlex.quote(expected)
    argv = ['ssh', '-i', site['ssh_key'], '-o', 'BatchMode=yes', '-o', 'StrictHostKeyChecking=yes',
            '-o', 'UserKnownHostsFile=' + site['known_hosts'], '-o', 'ConnectTimeout=15',
            'ubuntu@' + site['worker_ip'], remote]
    result = subprocess.run(argv, input=REMOTE_CHECK, text=True, capture_output=True, check=True, timeout=60)
    worker = json.loads(result.stdout)
    observed = {'idle': True, 'instance_id': site['worker_id'], 'agfi': AGFI,
                'driver_sha256': DRIVER_SHA, 'shell': '0x10212415', 'sdk': SDK}
    if any(worker.get(key) != value for key, value in observed.items()):
        raise ValueError('incomplete live worker preflight')
    return {'schema_version': 1, 'checked_at': time.time(), 'expires_after_seconds': 300,
            'platform_sha256': sha(platform_path), 'worker': worker,
            'hardware_gate_sha256': RECORDS['saturn-hardware-gate.json'], 'read_only': True,
            'reservation_held_after_check': False}
