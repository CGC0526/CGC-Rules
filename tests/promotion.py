"""Local promotion tests; no HTTP, release writes or production refs."""
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'build'))
import promotion as p

SRC, PRIOR, TREE, OBJ = ('a' * 40, 'b' * 40, 'c' * 40, 'd' * 40)
STABLE, MAIN = 'refs/heads/stable', 'refs/heads/main'
VERSION_REFS = ['refs/heads/candidate-3.2.1', 'refs/heads/verified-3.2.1', 'refs/tags/v3.2.1']


class Candidate(unittest.TestCase):
    def test_main_run_origin(self):
        fields = {'status': 'completed', 'conclusion': 'success', 'event': 'push',
                  'path': '.github/workflows/check.yml', 'head_branch': 'main',
                  'head_sha': SRC, 'head_repository': {'full_name': p.REPO},
                  'repository': {'full_name': p.REPO}, 'run_attempt': 2,
                  'workflow_id': 202, 'id': 404}
        self.assertEqual(p.check_origin_run(fields, SRC, 202, 404, 2), f'release-candidate-{SRC}-2')
        for key, value in {'event': 'workflow_dispatch', 'path': 'wrong.yml', 'head_sha': PRIOR,
                           'conclusion': 'failure', 'head_branch': 'fork', 'id': 101,
                           'workflow_id': 101, 'run_attempt': 1, 'head_repository': {'full_name': 'Other/fork'}}.items():
            with self.subTest(key=key), self.assertRaises(ValueError):
                p.check_origin_run(dict(fields, **{key: value}), SRC, 202, 404, 2)

    def test_payload_binding_and_traversal(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            archive = root / 'candidate.tar.gz'
            receipt = {'source': SRC, 'version': '3.2.1'}
            input_file = root / 'input'
            input_file.write_bytes(b'expected bytes')
            manifest = {'source': SRC, 'version': '3.2.1',
                        'files': {'table.txt': {'bytes': 14, 'sha256': p.sha(input_file)}}}
            manifest_bytes = json.dumps(manifest).encode()
            input_file.write_bytes(manifest_bytes)
            receipt['manifest_sha256'] = p.sha(input_file)
            input_file.write_bytes(b'csv')
            receipt['catalog_sha256'] = p.sha(input_file)
            for member in ('dist/table.txt', 'dist/../escape.txt'):
                with tarfile.open(archive, 'w:gz') as t:
                    for path, body in [('dist/manifest.json', manifest_bytes), (member, b'expected bytes'),
                                       ('catalog.csv', b'csv')]:
                        info = tarfile.TarInfo(path)
                        info.size = len(body)
                        t.addfile(info, io.BytesIO(body))
                receipt['package_sha256'] = p.sha(archive)
                dest = root / member.split('/')[-1]
                if 'escape' in member:
                    with self.assertRaisesRegex(ValueError, 'unsafe member path'):
                        p.unpack(archive, receipt, dest)
                    continue
                p.unpack(archive, receipt, dest)
                p.verify_files(dest / 'dist', receipt, dest / '.audit/catalog.csv')
                (dest / 'dist/table.txt').write_bytes(b'changed bytes')
                with self.assertRaisesRegex(ValueError, 'payload mismatch'):
                    p.verify_files(dest / 'dist', receipt, dest / '.audit/catalog.csv')

    def test_deterministic_product_object(self):
        oldcwd = Path.cwd()
        with tempfile.TemporaryDirectory() as d:
            try:
                os.chdir(d)
                p.run('git', 'init', '-q')
                git_env = dict(os.environ, **p.IDENTITY)
                p.run('git', 'commit', '-qm', 'source', '--allow-empty', env=git_env)
                source = p.cmd('git', 'rev-parse', 'HEAD')
                p.DIST.mkdir()
                f = p.DIST / 'a.txt'
                f.write_text('hello')
                tree, obj = p.product_objects(source, source, '3.2.1')
                os.utime(f, (60, 60))
                self.assertEqual((tree, obj), p.product_objects(source, source, '3.2.1'))
                self.assertEqual('a.txt', p.cmd('git', 'ls-tree', '--name-only', obj))
                self.assertEqual(source, p.cmd('git', 'rev-parse', obj + '^'))
                f.write_text('world')
                self.assertNotEqual((tree, obj), p.product_objects(source, source, '3.2.1'))
            finally:
                os.chdir(oldcwd)


class Promotion(unittest.TestCase):
    def scenario(self, remote, fail_catalog=False, fail_readback=False, fail_source=False):
        calls = []
        receipt = {'source': SRC, 'prior_stable': PRIOR, 'version': '3.2.1', 'tree': TREE,
                   'product': OBJ, 'catalog_sha256': 'c' * 64}
        def call(*args):
            calls.append(args)
            if fail_source and 'build/upstream.py' in args:
                raise subprocess.CalledProcessError(1,args)
            if args[:2] == ('git', 'push'):
                remote[STABLE] = OBJ
            if args[-2:] == ('build/verify.py', 'stable') and fail_readback:
                raise subprocess.CalledProcessError(1, args)
        def release(*args, create):
            calls.append(('catalog', create))
            if fail_catalog:
                raise ValueError('bad catalog')
        def ref(name, obj):
            calls.append(('ref', name))
            remote[name] = obj
        with patch.multiple(p, parse_receipt=lambda _: receipt, sha=lambda _: 'a' * 64,
                            verify_files=lambda *a: None, product_objects=lambda *a: (TREE, OBJ),
                            refs=lambda: dict(remote), run=call, ensure_ref=ref, release_assets=release), \
             patch.dict(os.environ, {'REVIEWED_RECEIPT': 'a' * 64, 'GITHUB_SHA': SRC}), \
             patch.object(p.time, 'sleep'):
            try:
                p.promote()
            except ValueError as e:
                return calls, str(e)
        return calls, None

    def test_stable_last_then_resume_no_repush(self):
        remote = {MAIN: SRC, STABLE: PRIOR}
        calls, err = self.scenario(remote, fail_readback=True)
        self.assertIn('already switched', err)
        self.assertEqual(remote[STABLE], OBJ)
        push = next(i for i, c in enumerate(calls) if c[:2] == ('git', 'push'))
        self.assertLess(calls.index(('ref', VERSION_REFS[2])), push)
        self.assertLess(calls.index(('catalog', True)), push)
        calls, err = self.scenario(remote)
        self.assertIsNone(err)
        self.assertIn(('catalog', False), calls)
        self.assertFalse(any(c[:2] == ('git', 'push') for c in calls))

    def test_source_gate_before_any_publication(self):
        remote={MAIN:SRC,STABLE:PRIOR}
        with self.assertRaises(subprocess.CalledProcessError):
            self.scenario(remote,fail_source=True)
        self.assertEqual(remote,{MAIN:SRC,STABLE:PRIOR})
        calls,err=self.scenario(remote)
        self.assertIsNone(err)
        check=(sys.executable,'build/upstream.py','--prior-stable',PRIOR)
        self.assertIn(check,calls)
        self.assertLess(calls.index(check),calls.index(('ref',VERSION_REFS[0])))

    def test_bad_catalog_or_conflicting_release_never_cuts_stable(self):
        remote = {MAIN: SRC, STABLE: PRIOR}
        calls, err = self.scenario(remote, fail_catalog=True)
        self.assertEqual(err, 'bad catalog')
        self.assertEqual(remote[STABLE], PRIOR)
        calls, err = self.scenario({MAIN: SRC, STABLE: PRIOR, VERSION_REFS[2]: PRIOR})
        self.assertEqual(err, 'same-version ref conflict')
        self.assertEqual(calls, [])


if __name__ == '__main__':
    unittest.main()
