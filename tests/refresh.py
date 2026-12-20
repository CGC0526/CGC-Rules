"""Offline regression: harmless upstream changes stage successfully without touching inputs."""
import copy
import hashlib
import json
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, 'build')
import refresh

class RefreshTest(unittest.TestCase):
    def test_api_token_scope(self):
        from verify import upstream_headers
        env={'GITHUB_ACTIONS':'true','CGC_UPSTREAM_API_TOKEN':'synthetic-ci-token'}
        good='https://api.github.com/repos/v2fly/domain-list-community'
        with patch.dict(os.environ,env,clear=True):
            self.assertEqual(upstream_headers(good)['Authorization'],'Bearer synthetic-ci-token')
            self.assertEqual(upstream_headers(good+'/commits/master')['Authorization'],'Bearer synthetic-ci-token')
            for url in ('https://raw.githubusercontent.com/v2fly/domain-list-community/master/LICENSE',
                        'https://cdn.jsdelivr.net/gh/v2fly/domain-list-community@master/LICENSE',
                        'http://api.github.com/repos/v2fly/domain-list-community',
                        'https://api.github.com.example.org/repos/v2fly/domain-list-community',
                        'https://api.github.com@other.example/repos/v2fly/domain-list-community',
                        'https://api.github.com/rate_limit'):
                self.assertNotIn('Authorization',upstream_headers(url))
        with patch.dict(os.environ,{'CGC_UPSTREAM_API_TOKEN':'synthetic-ci-token'},clear=True):
            self.assertNotIn('Authorization',upstream_headers(good))
    def test_changed_snapshot(self):
        original = json.loads(Path('sources/lock.json').read_bytes())
        lock = copy.deepcopy(original)
        sha = hashlib.sha1(str(id(self)).encode()).hexdigest()
        root = Path('.audit') / sha
        self.assertFalse(root.exists())
        self.addCleanup(lambda: refresh.shutil.rmtree(root, ignore_errors=True))
        repo = lock['project']
        input_path = next(p for p in lock['hashes']
                          if p.startswith('sources/data/') and len(Path(p).read_bytes().splitlines()) >= 20)
        urls = {lock['telegram'] if p.endswith('.txt') else
                f'https://raw.githubusercontent.com/{repo}/{sha}/' +
                ('LICENSE' if 'LICENSE' in p else p.removeprefix('sources/')): p
                for p in lock['hashes']}
        bytes_path = next(p for p in lock['hashes'] if p.startswith('sources/data/')
                          and p != input_path and b'\n' in Path(p).read_bytes()
                          and b'\r' not in Path(p).read_bytes())
        before_bytes = Path(bytes_path).read_bytes()
        changed_bytes = before_bytes.replace(b'\n', b'\r\n')
        before = Path(input_path).read_bytes()
        changed = before + b'\n# offline review fixture\n'
        def get(url):
            path = urls[url]
            return changed if path == input_path else changed_bytes if path == bytes_path else Path(path).read_bytes()
        with patch.object(refresh, 'get', side_effect=get):
            self.assertTrue(refresh.stage(repo, sha, lock))
        evidence = json.loads(Path('sources/region-classification.json').read_bytes())
        self.assertEqual(evidence['commit'], original['commit'])
        self.assertEqual(json.loads((root/'sources/region-classification.json').read_bytes()),
                         dict(evidence, commit=sha))
        self.assertEqual((root/'LICENSE').read_bytes(), Path('LICENSE').read_bytes())
        self.assertEqual((root/input_path).read_bytes(), changed)
        self.assertEqual(Path(input_path).read_bytes(), before)
        self.assertEqual((root/bytes_path).read_bytes(), changed_bytes)
        self.assertEqual(Path(bytes_path).read_bytes(), before_bytes)
        self.assertIn('byte-only change', (root/'review.diff').read_text())
        self.assertEqual(json.loads(Path('sources/lock.json').read_bytes()), original)
        self.assertEqual(json.loads((root/'dist/manifest.json').read_bytes())['source'], sha)
        self.assertIn('offline review fixture', (root/'review.diff').read_text())

if __name__ == '__main__':
    unittest.main()
