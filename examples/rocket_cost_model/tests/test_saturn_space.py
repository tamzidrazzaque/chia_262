"""Evidence-preserving sparse image maintenance on temporary fixture files."""

import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import unittest

from examples.rocket_cost_model.saturn_space import (
    SCRIPT, stage_workload_allowlist, verify_failed_cleanup_archive,
    verify_historical_cleanup_stage,
)


class SpaceTests(unittest.TestCase):
    def test_stage_cleanup_allowlist_uses_only_recorded_workload_ids(self):
        current = 'saturn-generic-c-' + 'a' * 24
        prior = 'saturn-generic-c-' + 'b' * 24
        self.assertEqual(stage_workload_allowlist(
            {'name': current, 'prior_generated_workloads': [prior]}), [current, prior])
        with self.assertRaises(ValueError):
            stage_workload_allowlist({'name': current, 'prior_generated_workloads': 'unexpected'})

    def test_historical_generic_cleanup_uses_generic_stage_verifier(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as directory:
            stage = Path(directory)
            plan = {'identity': {'manifest_sha256': 'a' * 64}}
            (stage / 'plan.json').write_text(json.dumps(plan))
            with patch('examples.rocket_cost_model.microbench.generic_c_lane_v1.adapter.verify_stage',
                       return_value=plan) as verify:
                self.assertEqual(verify_historical_cleanup_stage(stage), plan)
                verify.assert_called_once_with(stage)

    def test_compaction_preserves_every_byte(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / 'fixture.img'
            data = b'fixture' + bytes(1024 * 1024)
            path.write_bytes(data)
            result = subprocess.run([sys.executable, '-c', SCRIPT,
                json.dumps({'root': str(root), 'paths': [str(path)]})],
                text=True, capture_output=True, check=True)
            self.assertEqual(path.read_bytes(), data)
            record = json.loads(result.stdout)
            self.assertEqual(record['images'][0]['sha256'], hashlib.sha256(data).hexdigest())

    def test_symlink_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / 'target.img'
            target.write_bytes(b'fixture')
            link = root / 'link.img'
            link.symlink_to(target)
            result = subprocess.run([sys.executable, '-c', SCRIPT,
                json.dumps({'root': str(root), 'paths': [str(link)]})],
                text=True, capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(target.read_bytes(), b'fixture')

    def test_worker_copy_removal_requires_receipt_hash(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / 'completed.img'
            data = b'validated worker image'
            path.write_bytes(data)
            digest = hashlib.sha256(data).hexdigest()
            result = subprocess.run([sys.executable, '-c', SCRIPT,
                json.dumps({'root': str(root), 'mode': 'remove',
                            'paths': [{'path': str(path), 'sha256': digest}]})],
                text=True, capture_output=True, check=True)
            self.assertFalse(path.exists())
            record = json.loads(result.stdout)
            self.assertEqual(record['status'], 'worker_copies_removed')
            self.assertEqual(record['images'][0]['sha256'], digest)
            self.assertGreaterEqual(record['images'][0]['removed_bytes'], len(data))

    def test_worker_copy_with_wrong_receipt_is_kept(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / 'completed.img'
            path.write_bytes(b'validated worker image')
            result = subprocess.run([sys.executable, '-c', SCRIPT,
                json.dumps({'root': str(root), 'mode': 'remove',
                            'paths': [{'path': str(path), 'sha256': '0' * 64}]})],
                text=True, capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(path.read_bytes(), b'validated worker image')

    def test_failed_guest_archive_must_match_stage_uart_and_job(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            stage = root / 'stage'
            failure_dir = stage / 'guest-failure-evidence'
            failure_dir.mkdir(parents=True)
            uart = b'Linux boot\nOops - illegal instruction\nKernel panic - not syncing\n'
            (failure_dir / 'uartlog').write_bytes(uart)
            failure = {'job': 'saturn-spec-' + 'a' * 24,
                       'uart_sha256': hashlib.sha256(uart).hexdigest()}
            (failure_dir / 'failure.json').write_text(json.dumps(failure))
            archive_path = root / 'evidence.tar.gz'
            with tarfile.open(archive_path, 'w:gz') as archive:
                archive.add(failure_dir / 'failure.json', arcname='stage/guest-failure-evidence/failure.json')
                archive.add(failure_dir / 'uartlog', arcname='stage/guest-failure-evidence/uartlog')
            plan = {'name': failure['job']}
            _, classification = verify_failed_cleanup_archive(
                plan, stage, archive_path, hashlib.sha256(archive_path.read_bytes()).hexdigest())
            self.assertEqual(classification, 'guest-failure')

    def test_failed_run_archive_requires_nonzero_bound_statuses(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            stage = root / 'stage'
            stage.mkdir()
            identity = {'benchmark': '605.mcf_s', 'bundle_sha256': 'a' * 64,
                        'role': '2-generic-vector', 'sample': 2, 'phase': 'baseline',
                        'worker_id': 'i-test', 'platform_sha256': 'b' * 64,
                        'agfi': 'agfi-012e92467d7d2149a',
                        'driver_sha256': '5d3353ea8e6bf2891555da3d7b29122b1143a2e3d8c61a2a55741f1fd0bc94bd',
                        'protocol': 'riscv-rdcycle-process-v1'}
            members = {'run/result/identity.json': json.dumps(identity).encode(),
                       'run/result/job.status': b'255\n',
                       'run/result/collection.status': b'1\n',
                       'run/result/cycles.txt': b'command_status=255\n'}
            archive_path = root / 'evidence.tar.gz'
            with tarfile.open(archive_path, 'w:gz') as archive:
                for name, data in members.items():
                    info = tarfile.TarInfo(name)
                    info.size = len(data)
                    archive.addfile(info, io.BytesIO(data))
            plan = {'name': 'saturn-spec-' + 'c' * 24, 'identity': identity}
            _, classification = verify_failed_cleanup_archive(
                plan, stage, archive_path, hashlib.sha256(archive_path.read_bytes()).hexdigest())
            self.assertEqual(classification, 'workload-or-collection-failure')

    def test_failed_run_archive_rejects_correct_status_or_wrong_identity(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            stage = root / 'stage'
            stage.mkdir()
            identity = {'benchmark': '605.mcf_s', 'bundle_sha256': 'a' * 64,
                        'role': '2-generic-vector', 'sample': 2, 'phase': 'baseline',
                        'worker_id': 'i-test', 'platform_sha256': 'b' * 64,
                        'agfi': 'agfi-012e92467d7d2149a',
                        'driver_sha256': '5d3353ea8e6bf2891555da3d7b29122b1143a2e3d8c61a2a55741f1fd0bc94bd',
                        'protocol': 'riscv-rdcycle-process-v1'}
            members = {'run/result/identity.json': json.dumps(identity).encode(),
                       'run/result/job.status': b'0\n',
                       'run/result/collection.status': b'0\n',
                       'run/result/cycles.txt': b'command_status=0\n'}
            archive_path = root / 'evidence.tar.gz'
            with tarfile.open(archive_path, 'w:gz') as archive:
                for name, data in members.items():
                    info = tarfile.TarInfo(name)
                    info.size = len(data)
                    archive.addfile(info, io.BytesIO(data))
            plan = {'name': 'saturn-spec-' + 'c' * 24, 'identity': identity}
            with self.assertRaises(ValueError):
                verify_failed_cleanup_archive(
                    plan, stage, archive_path, hashlib.sha256(archive_path.read_bytes()).hexdigest())
