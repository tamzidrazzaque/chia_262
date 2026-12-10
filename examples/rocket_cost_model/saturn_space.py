"""Maintain completed images and optionally remove redundant worker copies."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import shlex
import subprocess
import sys
import tarfile
import urllib.request

from examples.rocket_cost_model.saturn_spec.execution import ssh_args
from examples.rocket_cost_model.saturn_spec.bundle import AGFI, DRIVER_SHA, canonical, sha, verify
from examples.rocket_cost_model.saturn_spec.platform import SDK, preflight, verify_platform
from examples.rocket_cost_model.saturn_spec.staging import files_hashes, read_json, verify_stage


def stage_workload_allowlist(plan):
    """Return the exact workload IDs already recorded by a generated stage."""
    prior = plan.get('prior_generated_workloads', ())
    if not isinstance(prior, (tuple, list)):
        raise ValueError('invalid prior generated workload list')
    return [plan['name'], *prior]


def verify_historical_cleanup_stage(directory, additional_allowlist=()):
    """Admit cleanup when only the mutable platform-lock snapshot has drifted."""
    out = Path(directory)
    plan = read_json(out / 'plan.json')
    site = verify_platform(plan['platform'], allowed_workload=[
        *stage_workload_allowlist(plan), *additional_allowlist])
    identity = plan['identity']
    if sha(plan['platform']) == identity['platform_sha256']:
        return verify_stage(out)
    checks = {
        'overlay': files_hashes(out / 'overlay') == plan['overlay_sha256'],
        'workload': sha(out / 'workload.json') == plan['workload_sha256'],
        'runtime': sha(out / 'config_runtime.yaml') == plan['runtime_sha256'],
        'hwdb': sha(out / 'config_hwdb.yaml') == plan['hwdb_sha256'],
        'adapter': sha(out / 'native-manager-staged.py') == plan['adapter_sha256'],
        'stage_identity': read_json(out / 'overlay/root/saturn-spec/stage-identity.json') ==
                          {'image_id': plan['image_id'], **identity},
        'image_id': plan['image_id'] == canonical({
            'identity': identity,
            'runner_sha256': hashlib.sha256(
                (out / 'overlay/root/saturn-spec/run.sh').read_bytes()).hexdigest()}),
    }
    if not all(checks.values()):
        raise ValueError('historical stage has altered non-platform evidence')
    manifest = verify(out / 'overlay/root/saturn-spec/bundle', identity['bundle_sha256'],
                      site['readelf'], site['objdump'])
    expected = {'role': manifest['role'], 'benchmark': manifest['benchmark'],
                'input_id': manifest['input_id'], 'worker_id': site['worker_id'],
                'agfi': AGFI, 'driver_sha256': DRIVER_SHA, 'vlen_bits': 256,
                'protocol': 'busybox-time-posix-elapsed-v1'}
    if any(identity.get(key) != value for key, value in expected.items()) or \
            identity.get('phase') not in ('baseline', 'search', 'confirmation', 'holdout') or \
            plan['expected_bootbinary_sha256'] != site['artifacts']['base_bootbinary']['sha256'] or \
            plan['name'] != 'saturn-spec-' + plan['image_id'][:24]:
        raise ValueError('historical stage is not bound to the current worker and accepted Saturn target')
    from examples.rocket_cost_model.saturn_spec.staging import runner
    if (out / 'overlay/root/saturn-spec/run.sh').read_text() != runner(manifest, identity):
        raise ValueError('historical stage runner differs from its admitted workload')
    image = read_json(out / 'image-receipt.json')
    if image.get('image_id') != plan['image_id'] or image.get('plan_sha256') != sha(out / 'plan.json') or \
            image.get('runtime_sha256') != plan['runtime_sha256'] or \
            Path(image['rootfs']).name != plan['name'] + '.img' or \
            Path(image['bootbinary']).resolve() != Path(site['artifacts']['base_bootbinary']['path']).resolve():
        raise ValueError('historical image receipt is not bound to the completed stage')
    if sha(image['rootfs']) != image.get('rootfs_sha256') or \
            sha(image['bootbinary']) != image.get('bootbinary_sha256'):
        raise ValueError('historical manager image bytes differ from their receipt')
    from examples.rocket_cost_model.saturn_spec.results import validate_completion
    completion = read_json(out / 'runworkload-completion.json')
    preflight = read_json(out / 'preflight.json')
    validate_completion(plan, image, completion, preflight)
    for key, receipt in (('plan_sha256', out / 'plan.json'),
                         ('image_receipt_sha256', out / 'image-receipt.json'),
                         ('preflight_sha256', out / 'preflight.json')):
        if completion.get(key) != sha(receipt):
            raise ValueError('historical completion receipt does not bind its execution inputs')
    result = read_json(out / 'collection/result.json')
    if result.get('status') != 'correct' or result.get('image_id') != plan['image_id'] or \
            result.get('identity') != identity or \
            result.get('image_receipt_sha256') != sha(out / 'image-receipt.json') or \
            result.get('completion_sha256') != sha(out / 'runworkload-completion.json'):
        raise ValueError('historical stage has no complete correctness receipt')
    return plan


def verify_failed_cleanup_archive(plan, stage, evidence_archive, evidence_sha256):
    """Require archived evidence proving this exact stage did not complete correctly."""
    stage = Path(stage)
    archive_path = Path(evidence_archive)
    if archive_path.is_symlink() or not archive_path.is_file() or archive_path.stat().st_size > 64 * 1024 * 1024 \
            or sha(archive_path) != evidence_sha256:
        raise ValueError('failed-run evidence archive is missing or its hash differs')
    try:
        with tarfile.open(archive_path, 'r:gz') as archive:
            members = archive.getmembers()
            if not members or any(not m.isfile() and not m.isdir() for m in members):
                raise ValueError('evidence archive contains links or special files')
            if any(Path(m.name).is_absolute() or '..' in Path(m.name).parts for m in members):
                raise ValueError('evidence archive contains an unsafe path')

            def member_bytes(suffix):
                matches = [m for m in members if m.isfile() and m.name.endswith(suffix)]
                if len(matches) != 1:
                    raise ValueError('evidence archive must contain exactly one ' + suffix)
                if matches[0].size > 32 * 1024 * 1024:
                    raise ValueError('archived evidence member exceeds the bounded cleanup limit')
                stream = archive.extractfile(matches[0])
                if stream is None:
                    raise ValueError('cannot read archived evidence ' + suffix)
                return stream.read()

            failure_path = stage / 'guest-failure-evidence/failure.json'
            if failure_path.is_file():
                failure = read_json(failure_path)
                uart_path = stage / 'guest-failure-evidence/uartlog'
                uart = uart_path.read_bytes()
                archived_failure = json.loads(member_bytes('guest-failure-evidence/failure.json'))
                archived_uart = member_bytes('guest-failure-evidence/uartlog')
                if archived_failure != failure or failure.get('job') != plan['name'] or \
                        failure.get('uart_sha256') != sha(uart_path) \
                        or hashlib.sha256(archived_uart).hexdigest() != failure.get('uart_sha256'):
                    raise ValueError('archived panic evidence does not bind the exact failed guest')
                if not any(marker in uart for marker in (b'Kernel panic', b'*** FAILED ***', b'Illegal instruction')):
                    raise ValueError('guest failure receipt lacks a fatal UART marker')
                classification = 'guest-failure'
            else:
                identity = json.loads(member_bytes('/result/identity.json'))
                job_status = int(member_bytes('/result/job.status').decode().strip())
                collection_status = int(member_bytes('/result/collection.status').decode().strip())
                cycles = member_bytes('/result/cycles.txt').decode(errors='strict')
                command = re.search(r'(?m)^command_status=(-?\d+)$', cycles)
                expected = {
                    'benchmark': plan['identity']['benchmark'],
                    'bundle_sha256': plan['identity']['bundle_sha256'],
                    'role': plan['identity']['role'], 'sample': plan['identity']['sample'],
                    'phase': plan['identity']['phase'], 'worker_id': plan['identity']['worker_id'],
                    'platform_sha256': plan['identity']['platform_sha256'],
                    'agfi': AGFI, 'driver_sha256': DRIVER_SHA,
                    'protocol': plan['identity']['protocol'],
                }
                if identity != plan['identity'] or any(identity.get(key) != value for key, value in expected.items()) \
                        or job_status == 0 or collection_status == 0 or command is None \
                        or int(command.group(1)) == 0:
                    raise ValueError('archived workload failure does not bind the exact failed stage')
                classification = 'workload-or-collection-failure'
    except (tarfile.TarError, OSError, UnicodeError, json.JSONDecodeError) as error:
        raise ValueError('failed-run evidence archive is invalid') from error
    return plan, classification


SCRIPT = r'''
import hashlib,json,os,stat,subprocess,sys,urllib.request
from pathlib import Path
request=json.loads(sys.argv[1])
if subprocess.run(['pgrep','-x','FireSim-f2'],stdout=subprocess.DEVNULL).returncode == 0:
    raise RuntimeError('simulation is active; refuse image maintenance')
screens=subprocess.run(['screen','-ls'],capture_output=True,text=True)
if 'fsim' in screens.stdout:
    raise RuntimeError('simulation screen is active; refuse image maintenance')
mode=request.get('mode','compact')
if mode not in ('compact','remove'):
    raise ValueError('unsupported image maintenance mode')
if mode == 'remove' and request.get('worker'):
    expected=request['worker']
    def run(*args): return subprocess.check_output(args,text=True).strip()
    if run('git','-C','/home/ubuntu/aws-fpga','rev-parse','HEAD') != expected['sdk']:
        raise RuntimeError('worker SDK differs')
    imds='http://169.254.169.254/latest'
    token=urllib.request.urlopen(urllib.request.Request(
        imds+'/api/token', method='PUT',
        headers={'X-aws-ec2-metadata-token-ttl-seconds':'60'}),timeout=5).read().decode()
    instance=urllib.request.urlopen(urllib.request.Request(
        imds+'/meta-data/instance-id',
        headers={'X-aws-ec2-metadata-token':token}),timeout=5).read().decode()
    if instance != expected['instance']:
        raise RuntimeError('wrong physical worker')
    slot=run('sudo','-n','fpga-describe-local-image','-S','0','-H')
    if not {expected['agfi'],'loaded','0x10212415'}.issubset(set(slot.split())):
        raise RuntimeError('wrong loaded image/shell')
    driver='/home/ubuntu/sim_slot_0/FireSim-f2'
    if hashlib.sha256(Path(driver).read_bytes()).hexdigest() != expected['driver']:
        raise RuntimeError('deployed driver differs')
records=[]
if mode == 'remove' and request.get('images'):
    root=Path(request['root']).resolve()
    if root != Path('/home/ubuntu/sim_slot_0'):
        raise ValueError('unexpected worker image root')
    items=[]
    for item in request['images']:
        name=item['name']
        if '/' in name or name in ('.','..') or not name.endswith('.img'):
            raise ValueError('unsafe exact worker image name')
        items.extend([{'path':str(root/name),'sha256':item['sha256']},
                      {'path':str(root/'rsyncdir'/name),'sha256':item['sha256']}])
else:
    items=request['paths']
for item in items:
    name=item['path'] if isinstance(item,dict) else item
    path=Path(name)
    root=Path(request['root']).resolve()
    if path.is_symlink() or not path.resolve().is_relative_to(root) or not path.name.endswith('.img'):
        raise ValueError('unsafe completed image path')
    if path.parent.is_symlink() or not path.parent.resolve().is_relative_to(root):
        raise ValueError('worker image parent escaped its admitted slot')
    if mode == 'remove' and not path.exists():
        records.append({'file': path.name, 'status': 'already_absent'})
        continue
    before=path.stat()
    if not stat.S_ISREG(before.st_mode) or before.st_nlink!=1:
        raise ValueError('completed image must be an unshared regular file')
    if str(path) in Path('/proc/mounts').read_text():
        raise RuntimeError('image is mounted')
    if subprocess.check_output(['losetup','-j',str(path)],text=True).strip():
        raise RuntimeError('image has an attached loop device')
    def digest():
        h=hashlib.sha256()
        with path.open('rb') as stream:
            for chunk in iter(lambda:stream.read(1024*1024),b''):
                h.update(chunk)
        return h.hexdigest()
    checksum=digest()
    if mode=='remove':
        expected=item.get('sha256') if isinstance(item,dict) else None
        if not isinstance(expected,str) or (checksum!=expected and not request.get('allow_modified', False)):
            raise ValueError('worker image hash does not match completed image receipt')
        allocated=before.st_blocks*512
        path.unlink()
        directory=os.open(path.parent,os.O_RDONLY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
        records.append({'file':path.name,'sha256':checksum,'expected_sha256':expected,
                        'receipt_hash_match':checksum == expected,'removed_bytes':allocated})
        continue
    subprocess.run(['fallocate','--dig-holes',str(path)],check=True)
    after=path.stat()
    if digest()!=checksum or after.st_size!=before.st_size or after.st_ino!=before.st_ino:
        raise RuntimeError('image identity changed during compaction')
    records.append({'file':path.name,'sha256':checksum,
                    'reclaimed_bytes':max(0,(before.st_blocks-after.st_blocks)*512)})
print(json.dumps({'status':'worker_copies_removed' if mode=='remove' else 'preserved',
                  'images':records}))
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage', type=Path, required=True)
    parser.add_argument('--prune-worker-images', action='store_true',
                        help='remove receipt-matching worker copies; keep manager image and all evidence')
    parser.add_argument('--prune-historical-worker-images', action='store_true',
                        help='same cleanup for completed stages whose platform-lock file later changed')
    parser.add_argument('--prune-incomplete-worker-images', action='store_true',
                        help='remove hash-matching copies after successful infrasetup when runworkload never started')
    parser.add_argument('--prune-failed-worker-images', action='store_true',
                        help='remove exact failed-run worker images after archived evidence and fresh idle checks')
    parser.add_argument('--evidence-archive', type=Path,
                        help='private gzip tar archive with evidence for the failed run')
    parser.add_argument('--evidence-sha256', help='expected SHA-256 for --evidence-archive')
    parser.add_argument('--allowlist-stage', type=Path,
                        help='verified prepared stage whose recorded prior workload IDs explain newer descriptors')
    parser.add_argument('--receipt-out', type=Path,
                        help='write a private cleanup receipt using exclusive creation')
    args = parser.parse_args()
    modes = sum((args.prune_worker_images, args.prune_historical_worker_images,
                 args.prune_incomplete_worker_images, args.prune_failed_worker_images))
    if modes > 1:
        parser.error('choose only one worker-image cleanup mode')
    incomplete = args.prune_incomplete_worker_images
    failed = args.prune_failed_worker_images
    additional_allowlist = []
    if args.allowlist_stage is not None:
        if not args.prune_historical_worker_images:
            parser.error('--allowlist-stage requires --prune-historical-worker-images')
        from examples.rocket_cost_model.microbench.generic_c_lane_v1.adapter import (
            stage_workload_allowlist as generic_stage_allowlist,
            verify_stage as verify_generic_stage,
        )
        allow_plan = verify_generic_stage(args.allowlist_stage)
        additional_allowlist = generic_stage_allowlist(
            allow_plan['identity']['workload_id'], allow_plan['name'],
            allow_plan.get('prior_generated_workloads', ()))
    plan = (verify_historical_cleanup_stage(args.stage, additional_allowlist)
            if args.prune_historical_worker_images
            else verify_stage(args.stage))
    classification = None
    if failed:
        if args.evidence_archive is None or args.evidence_sha256 is None or \
                not re.fullmatch(r'[0-9a-f]{64}', args.evidence_sha256):
            parser.error('failed-run cleanup requires a hash-bound private evidence archive')
        _, classification = verify_failed_cleanup_archive(
            plan, args.stage, args.evidence_archive, args.evidence_sha256)
        start = read_json(args.stage / 'runworkload.started.json')
        completion = read_json(args.stage / 'runworkload-completion.json')
        image_receipt = read_json(args.stage / 'image-receipt.json')
        result_path = args.stage / 'collection/result.json'
        if (start.get('task') != 'runworkload' or completion.get('task') != 'runworkload' or
                start.get('image_id') != plan['image_id'] or completion.get('image_id') != plan['image_id'] or
                start.get('worker_id') != plan['identity']['worker_id'] or
                completion.get('worker_id') != plan['identity']['worker_id'] or
                completion.get('plan_sha256') != sha(args.stage / 'plan.json') or
                completion.get('image_receipt_sha256') != sha(args.stage / 'image-receipt.json') or
                image_receipt.get('image_id') != plan['image_id'] or
                (result_path.exists() and read_json(result_path).get('status') == 'correct')):
            raise ValueError('failed run receipts do not bind the exact stage or a successful result exists')
        if args.evidence_archive.is_symlink():
            raise ValueError('evidence archive must be a regular file')
    elif args.evidence_archive is not None or args.evidence_sha256 is not None:
        parser.error('evidence archive options require --prune-failed-worker-images')
    if incomplete:
        start = read_json(args.stage / 'infrasetup.started.json')
        completion = read_json(args.stage / 'infrasetup-completion.json')
        setup_preflight = args.stage / 'infrasetup-preflight.json'
        if not setup_preflight.is_file() or (args.stage / 'runworkload.started.json').exists() or \
                (args.stage / 'runworkload-completion.json').exists() or \
                (args.stage / 'collection/result.json').exists():
            raise ValueError('incomplete-stage cleanup requires successful infrasetup and no runworkload attempt')
        setup_preflight = read_json(setup_preflight)
        if start.get('task') != 'infrasetup' or completion.get('task') != 'infrasetup' or \
                completion.get('returncode') != 0 or start.get('image_id') != plan['image_id'] or \
                completion.get('image_id') != plan['image_id'] or \
                start.get('worker_id') != plan['identity']['worker_id'] or \
                completion.get('worker_id') != plan['identity']['worker_id'] or \
                completion.get('plan_sha256') != sha(args.stage / 'plan.json') or \
                completion.get('image_receipt_sha256') != sha(args.stage / 'image-receipt.json') or \
                completion.get('preflight_sha256') != sha(args.stage / 'infrasetup-preflight.json') or \
                setup_preflight.get('platform_sha256') != plan['identity']['platform_sha256']:
            raise ValueError('infrasetup completion does not bind this stage and its admitted image')
    elif not failed:
        receipt = read_json(args.stage / 'collection/result.json')
        if not args.prune_historical_worker_images and \
                (receipt.get('status') != 'correct' or receipt.get('image_id') != plan['image_id']):
            raise ValueError('completed validated collection required before maintenance')
    image = json.loads((args.stage / 'image-receipt.json').read_text())
    rootfs = Path(image['rootfs']).resolve()
    if rootfs.name != plan['name'] + '.img':
        raise ValueError('not the completed per-run rootfs')
    if sha(rootfs) != image.get('rootfs_sha256'):
        raise ValueError('manager rootfs does not match the completed image receipt')
    # A completed guest may have changed the worker copy. The preserved
    # manager image must remain hash-valid, but it need not be compacted or
    # unshared just to remove the exact workload-named copy from the worker.
    if not (args.prune_worker_images or args.prune_historical_worker_images or incomplete or failed):
        manager = subprocess.check_output([sys.executable, '-c', SCRIPT,
            json.dumps({'root': str(rootfs.parent), 'paths': [str(rootfs)]})], text=True)
    else:
        manager = json.dumps({'status': 'manager_image_preserved',
                              'sha256': image['rootfs_sha256']})
    site = verify_platform(plan['platform'], allowed_workload=[
        *stage_workload_allowlist(plan), *additional_allowlist])
    slot = '/home/ubuntu/sim_slot_0'
    name = plan['name'] + '0-' + rootfs.name
    pruning = args.prune_worker_images or args.prune_historical_worker_images or incomplete or failed
    if failed:
        before = preflight(plan['platform'], allowed_workload=plan['name'])
        request = {'root': slot, 'mode': 'remove', 'allow_modified': True,
                   'worker': {'sdk': SDK, 'instance': site['worker_id'], 'agfi': AGFI,
                              'driver': DRIVER_SHA},
                   'images': [{'name': name, 'sha256': image['rootfs_sha256']} ]}
        if args.receipt_out is not None:
            with args.receipt_out.with_suffix(args.receipt_out.suffix + '.started').open('x') as stream:
                stream.write(json.dumps({'status': 'cleanup_started', 'workload': plan['name'],
                                         'image_id': plan['image_id'],
                                         'image_sha256': image['rootfs_sha256'],
                                         'evidence_archive_sha256': args.evidence_sha256,
                                         'preflight': before}, indent=2) + '\n')
    else:
        request = {'root': slot, 'mode': 'remove' if pruning else 'compact',
                   'allow_modified': bool(args.prune_worker_images or args.prune_historical_worker_images),
                   'paths': ([{'path': slot + '/' + name, 'sha256': image['rootfs_sha256']},
                              {'path': slot + '/rsyncdir/' + name, 'sha256': image['rootfs_sha256']}]
                             if pruning else [slot + '/' + name, slot + '/rsyncdir/' + name])}
    command = 'flock -n /home/ubuntu/rocket-runtime.lock python3 -c ' + shlex.quote(SCRIPT) + ' ' + shlex.quote(json.dumps(request))
    worker = subprocess.check_output(ssh_args(site) + [command], text=True)
    output = {'manager': json.loads(manager), 'worker': json.loads(worker)}
    if failed:
        after = preflight(plan['platform'], allowed_workload=plan['name'])
        removed = sum(item.get('removed_bytes', 0) for item in output['worker']['images'])
        if removed <= 0:
            raise RuntimeError('failed-run cleanup removed no worker image bytes')
        output.update(failure_classification=classification,
                      evidence_archive_sha256=args.evidence_sha256,
                      worker_bytes_removed=removed,
                      preflight_before=before, preflight_after=after,
                      manager_image_preserved=True)
    rendered = json.dumps(output, indent=2)
    if args.receipt_out is not None:
        with args.receipt_out.open('x') as stream:
            stream.write(rendered + '\n')
    print(rendered)


if __name__ == '__main__':
    main()
