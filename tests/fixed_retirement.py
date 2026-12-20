"""Verify that an active retirement still points to intact, immutable history."""
import argparse
import hashlib
import json
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, '.')
from build.retire import load_regional

UPSTREAM = 'https://github.com/CGC0526/CGC-Rules.git'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def audit(reg, read):
    raw = read('manifest.json')
    if digest(raw) != reg['priorManifestSha256']:
        raise ValueError('historical Fixed manifest hash differs')
    files = json.loads(raw)['files']
    for path, entry in sorted(reg['paths'].items()):
        old = files.get(path)
        if not old or old['sha256'] != entry['sha256']:
            raise ValueError(f'historical Fixed inventory differs: {path}')
        body = read(path)
        if len(body) != old['bytes'] or digest(body) != entry['sha256']:
            raise ValueError(f'historical Fixed bytes differ: {path}')
    return len(reg['paths'])


class FixedRetirement(unittest.TestCase):
    def test_history_digest_and_missing_path_fail_closed(self):
        path = 'Surge/domain/example.list'
        body = b'.example.com\n'
        old = json.dumps({'files':{path:{'bytes':len(body),'sha256':digest(body)}}}).encode()
        reg = {'priorManifestSha256':digest(old),'paths':{path:{'sha256':digest(body)}}}
        data = {'manifest.json':old,path:body}
        self.assertEqual(audit(reg, data.__getitem__), 1)
        with self.assertRaisesRegex(ValueError, 'manifest hash'):
            audit(reg, {**data, 'manifest.json':old + b' '}.__getitem__)
        with self.assertRaisesRegex(ValueError, 'bytes differ'):
            audit(reg, {**data, path:b'.changed.com\n'}.__getitem__)
        with self.assertRaises(KeyError):
            audit(reg, {'manifest.json':old}.__getitem__)
        with self.assertRaisesRegex(ValueError, 'inventory differs'):
            audit({**reg,'paths':{'missing':{'sha256':digest(body)}}}, data.__getitem__)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fetch-fixed', action='store_true',
                        help='read-only fetch of the precise registered Git object when absent')
    parser.add_argument('--checkout', type=Path, default=Path('.'),
                        help='repository already holding the immutable Fixed object')
    args = parser.parse_args()
    result = unittest.TextTestRunner().run(unittest.defaultTestLoader.loadTestsFromTestCase(FixedRetirement))
    if not result.wasSuccessful():
        raise SystemExit(1)
    reg = load_regional()
    if not reg:
        print('No regional retirement registry')
        return
    fixed = reg['priorFixed']  # Loader validates the registered immutable object ID.
    git = ['git', '-C', str(args.checkout)]
    exists = subprocess.run([*git,'cat-file','-e',fixed+'^{commit}'], capture_output=True)
    if exists.returncode:
        if not args.fetch_fixed:
            raise RuntimeError(f'fixed historical commit not present: {fixed}')
        subprocess.run([*git,'fetch','--no-tags','--depth=1',UPSTREAM,fixed],check=True,timeout=90)
    count = audit(reg, lambda path: subprocess.check_output([*git,'show',fixed+':'+path]))
    print(f'Historical Fixed {fixed}: manifest and all {count} registered paths verified')


if __name__ == '__main__':
    main()
