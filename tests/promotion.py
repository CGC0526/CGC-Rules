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
    def test_real_promotion_order_and_retry(self):
        """Exercise promote, ensure_ref and release_assets. Only external I/O is simulated."""
        import hashlib
        from approval import approve
        sha=lambda data:hashlib.sha256(data).hexdigest()
        for fault in ('receipt.json','manifest.json','owner','trigger','ref','source','digest',
                      'missing','conflict','denied','duplicate','starter','bad-existing',
                      'upload-response','corrupt-readback','success'):
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp)
                receipt=dict(schema=1,source=SRC,prior_stable=PRIOR,tree=TREE,product=OBJ,
                             version='3.2.1',manifest_sha256=sha(b'm'),catalog_sha256=sha(b'csv'),
                             package_sha256='e'*64)
                data=json.dumps(receipt).encode()
                if fault!='missing':(root/'receipt.json').write_bytes(data)
                (root/'manifest.json').write_bytes(b'm')
                remote={MAIN:SRC,STABLE:PRIOR}
                if fault=='conflict':remote[VERSION_REFS[2]]=PRIOR
                writes=[]; verified=[]; releases=[]; assets={}
                def add_release():
                    releases.append(dict(tag_name='v3.2.1',draft=False,prerelease=False,assets=[]))
                if fault in ('duplicate','starter','bad-existing'):
                    add_release()
                    assets['receipt.json']=b'bad'
                    releases[0]['assets']=[dict(name='receipt.json',state='starter' if fault=='starter' else 'uploaded')]*(2 if fault=='duplicate' else 1)
                def api(*args):
                    if fault=='denied':raise PermissionError()
                    self.assertEqual(args[:2],('gh','api'))
                    return json.dumps([releases])
                def call(*args):
                    if args[:3]==('gh','attestation','verify'):
                        name=Path(args[3]).name
                        self.assertEqual(args[4:],('--repo',p.REPO,'--signer-workflow',p.REPO+'/.github/workflows/release.yml',
                                                   '--source-ref',MAIN,'--source-digest',SRC))
                        if fault==name:raise subprocess.CalledProcessError(1,args)
                        verified.append(name)
                    elif args[:2]==('git','push'):
                        ref=args[-1].split(':')[1]
                        writes.append(ref);remote[ref]=OBJ
                    elif args[:3]==('gh','release','create'):
                        writes.append('release');add_release()
                    elif args[:3]==('gh','release','upload'):
                        name=Path(args[4]).name
                        self.assertNotIn(name,assets)
                        writes.append(name);assets[name]=data if name=='receipt.json' else b'csv'
                        releases[0]['assets'].append(dict(name=name,state='uploaded'))
                        if fault=='upload-response' and name=='receipt.json':raise TimeoutError()
                    elif args[:3]==('gh','release','download'):
                        name=args[args.index('--pattern')+1]
                        (Path(args[-1])/name).write_bytes(b'bad' if fault=='corrupt-readback' and name=='receipt.json' else assets[name])
                    else:self.assertIn(args[1],('build/upstream.py','build/verify.py'))
                def invoke():
                    approve('wrong' if fault=='owner' else 'CGC0526','wrong' if fault=='trigger' else 'CGC0526',
                            'refs/heads/other' if fault=='ref' else MAIN,SRC,SRC)
                    p.promote()
                with patch.multiple(p,PACKAGE=root,DIST=root,AUDIT=root,refs=lambda:dict(remote),
                                    verify_files=lambda *args:None,product_objects=lambda *args:(TREE,OBJ),
                                    run=call,cmd=api),patch.object(p.time,'sleep'),patch.dict(os.environ,
                                    GITHUB_SHA=PRIOR if fault=='source' else SRC,
                                    REVIEWED_RECEIPT='0'*64 if fault=='digest' else sha(data)):
                    if fault!='success':
                        with self.assertRaises((OSError,ValueError,subprocess.CalledProcessError)):invoke()
                        print('promotion fixture',fault,'writes',writes)
                        self.assertEqual(remote[STABLE],PRIOR)
                        if fault not in ('upload-response','corrupt-readback'):
                            self.assertEqual(writes,[])
                            continue
                        if fault=='corrupt-readback':
                            previous=list(writes)
                            with self.assertRaises(ValueError):invoke()
                            self.assertEqual(writes,previous)
                            fault='recovered'
                    invoke()
                    self.assertEqual(verified[:2],['manifest.json','receipt.json'])
                    self.assertEqual(writes,[*VERSION_REFS,'release','catalog.csv','receipt.json',STABLE])
                    invoke()
                    self.assertEqual(len(writes),7)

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
        def release(*args, create, preflight=False):
            if preflight:return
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
