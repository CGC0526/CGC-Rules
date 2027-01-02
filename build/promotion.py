"""Freeze, restore and promote one reviewed artifact without rebuilding it."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
import zipfile

REPO = 'CGC0526/CGC-Rules'
AUDIT = Path('.audit')
PACKAGE = AUDIT / 'candidate'
DIST = Path('dist')
HEX = re.compile('^[0-9a-f]{40}$')
DIGEST = re.compile('^[0-9a-f]{64}$')
VERSION = re.compile(r'^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$')
PATH = re.compile(r'^[a-zA-Z0-9_./!@-]+$')
MAX_PACKAGE = 128_000_000
MAX_CONTENT = 400_000_000
MAX_FILES = 100_000
RECEIPT_KEYS = {'schema', 'source', 'prior_stable', 'version', 'tree', 'product',
                'manifest_sha256', 'catalog_sha256', 'package_sha256'}
IDENTITY = {'GIT_AUTHOR_NAME': 'CGC-Rules', 'GIT_COMMITTER_NAME': 'CGC-Rules',
            'GIT_AUTHOR_EMAIL': 'CGC0526@users.noreply.github.com',
            'GIT_COMMITTER_EMAIL': 'CGC0526@users.noreply.github.com'}


def require(test, message):
    if not test:
        raise ValueError(message)


def cmd(*args, env=None):
    return subprocess.check_output(args, env=env).decode().strip()


def run(*args, env=None):
    subprocess.run(args, env=env, check=True)


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def parse_receipt(path):
    require(path.stat().st_size < 4096, 'receipt is too large')
    r = json.loads(path.read_bytes())
    require(isinstance(r, dict) and set(r) == RECEIPT_KEYS and r['schema'] == 1, 'unknown receipt schema')
    for key, pattern in [('source', HEX), ('prior_stable', HEX), ('tree', HEX), ('product', HEX),
                         ('version', VERSION), ('manifest_sha256', DIGEST), ('catalog_sha256', DIGEST),
                         ('package_sha256', DIGEST)]:
        require(isinstance(r[key], str) and pattern.fullmatch(r[key]), 'invalid receipt field: ' + key)
    return r


def legal_path(path):
    return (PATH.fullmatch(path) and all(p and not p.startswith('.') for p in path.split('/')))


def verify_files(root, r, catalog):
    m = root / 'manifest.json'
    require(m.is_file() and not m.is_symlink() and sha(m) == r['manifest_sha256'], 'manifest mismatch')
    doc = json.loads(m.read_bytes())
    require(doc['version'] == r['version'] and doc['source'] == r['source'], 'manifest identity mismatch')
    inventory = set()
    for p in root.rglob('*'):
        require(not p.is_symlink() and (p.is_dir() or p.is_file()), 'unsafe artifact file')
        if p.is_file():
            inventory.add(p.relative_to(root).as_posix())
    require(inventory == set(doc['files']) | {'manifest.json'}, 'artifact inventory mismatch')
    for name, entry in doc['files'].items():
        require(legal_path(name), 'unsafe manifest path')
        f = root / name
        require(f.stat().st_size == entry['bytes'] and sha(f) == entry['sha256'], 'payload mismatch: ' + name)
    require(catalog.is_file() and not catalog.is_symlink() and sha(catalog) == r['catalog_sha256'], 'catalog mismatch')
    return doc


def product_objects(source, prior, version):
    require(all(HEX.fullmatch(x) for x in (source, prior)) and VERSION.fullmatch(version), 'invalid Git inputs')
    env = dict(os.environ, **IDENTITY)
    # Use the approved source's timestamp; retries restore precisely the same commit.
    date = '@' + cmd('git', 'show', '-s', '--format=%ct', source) + ' +0000'
    env.update(GIT_AUTHOR_DATE=date, GIT_COMMITTER_DATE=date)
    with tempfile.TemporaryDirectory() as tmp:
        env['GIT_INDEX_FILE'] = str(Path(tmp) / 'index')
        run('git', f'--work-tree={DIST.resolve()}', 'add', '-f', '-A', '--', '.', env=env)
        tree = cmd('git', 'write-tree', env=env)
        obj = cmd('git', 'commit-tree', tree, '-p', prior, '-m', f'CGC Rules {version}', env=env)
    return tree, obj


def refs():
    out = cmd('git', 'ls-remote', '--refs', 'origin', 'refs/heads/main', 'refs/heads/stable',
              'refs/heads/candidate-*', 'refs/heads/verified-*', 'refs/tags/v*')
    return {name: oid for oid, name in (row.split('\t') for row in out.splitlines())}


def product_change(prior, now):
    # Exact continuity, including any explicitly approved path retirements, is enforced
    # separately by tests/continuity.py, never by a blanket deletion exception here.
    require(VERSION.fullmatch(prior['version']) and VERSION.fullmatch(now['version']), 'invalid version')
    version = lambda m: tuple(int(x) for x in m['version'].split('.'))
    if version(prior) == version(now):
        return False
    require(version(prior) < version(now), 'version would go backwards')
    changed = any(prior['files'].get(k) != v for k, v in now['files'].items()
                  if v.get('client') or (v.get('aliasOf')
                     and now['files'].get(v['aliasOf'], {}).get('client')
                     and now['files'][v['aliasOf']]['sha256'] == v['sha256']
                     and now['shortPaths'].get(v['aliasOf']) == k))
    require(changed or bool(set(prior['files']) - set(now['files'])), 'no subscription change')
    return True


def read_baseline(prior):
    require(HEX.fullmatch(prior), 'invalid baseline')
    exists = subprocess.run(['git', 'cat-file', '-e', prior + '^{commit}'],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if exists.returncode:
        run('git', 'fetch', '--no-tags', '--depth=1', 'origin', prior)
    AUDIT.mkdir(exist_ok=True)
    baseline = AUDIT / 'prior.json'
    provenance = AUDIT / 'baseline.json'
    for file, name in [(baseline, 'manifest.json'), (provenance, 'provenance.json')]:
        file.write_bytes(subprocess.check_output(['git', 'show', prior + ':' + name]))
    return baseline, provenance


def retirement_digest(before, after):
    removed=sorted(set(before['files'])-set(after['files']))
    ids=sorted(set(before['services'])-set(after['services']))
    if not removed and not ids:
        return ''
    scope=dict(paths=removed, ids=ids, source=after['source'], previous=before['source'],
               registry=after.get('retiredPaths',{}))
    return hashlib.sha256(json.dumps(scope,sort_keys=True).encode()).hexdigest()


def prepare():
    require(os.environ.get('GITHUB_EVENT_NAME') == 'push' and os.environ.get('GITHUB_REF') == 'refs/heads/main',
            'only a full main push Verify may prepare a candidate')
    source = cmd('git', 'rev-parse', 'HEAD')
    remote = refs()
    if remote.get('refs/heads/main') != source:
        print('A newer main commit exists; no candidate for this run.')
        return
    prior = remote['refs/heads/stable']
    baseline, provenance = read_baseline(prior)
    now = json.loads((DIST / 'manifest.json').read_bytes())
    require(now['source'] == source, 'compiled source mismatch')
    if not product_change(json.loads(baseline.read_bytes()), now):
        print('Stable already has this version; no candidate.')
        return
    run(sys.executable, 'build/upstream.py', '--prior-stable', prior)
    run(sys.executable, 'tests/continuity.py', '--prior', str(baseline))
    run(sys.executable, 'build/report.py', str(provenance), '--prior-manifest', str(baseline))
    tree, obj = product_objects(source, prior, now['version'])
    PACKAGE.mkdir()
    try:
        run(sys.executable, 'build/index.py', obj)
        run(sys.executable, 'tests/continuity.py', '--catalog')
        shutil.copyfile('docs/catalog.csv', AUDIT / 'catalog.csv')
    finally:
        run('git', 'restore', '--', 'docs/catalog.csv', 'docs/CATALOG.md')
    catalog = AUDIT / 'catalog.csv'
    archive = PACKAGE / 'candidate.tar.gz'
    with tarfile.open(archive, 'w:gz') as tar:
        for f in sorted(DIST.rglob('*')):
            require(not f.is_symlink() and (f.is_dir() or f.is_file()), 'unsafe candidate path')
            if f.is_file():
                tar.add(f, arcname=f.as_posix(), recursive=False)
        tar.add(catalog, arcname='catalog.csv', recursive=False)
    require(archive.stat().st_size <= MAX_PACKAGE, 'candidate too large')
    r = {'schema': 1, 'source': source, 'prior_stable': prior, 'version': now['version'],
         'tree': tree, 'product': obj, 'manifest_sha256': sha(DIST / 'manifest.json'),
         'catalog_sha256': sha(catalog), 'package_sha256': sha(archive)}
    path = PACKAGE / 'receipt.json'
    path.write_text(json.dumps(r, sort_keys=True, indent=2) + '\n')
    verify_files(DIST, r, catalog)
    diff = json.loads((AUDIT / 'rule-diff.json').read_bytes())
    retired = set(now.get('retiredPaths', {})) - set(json.loads(baseline.read_bytes()).get('retiredPaths', {}))
    with open(os.environ['GITHUB_OUTPUT'], 'a') as f:
        print('ready=true', file=f)
        print('receipt=' + sha(path), file=f)
    with open(os.environ['GITHUB_STEP_SUMMARY'], 'a') as f:
        print(f"### CGC-Rules v{r['version']} frozen release candidate", file=f)
        scope=retirement_digest(json.loads(baseline.read_bytes()), now)
        if scope:
            print(f'- retirement_approval (only after explicit review): `{scope}`',file=f)
        for key, val in [('reviewed_source', source), ('candidate_run', os.environ['GITHUB_RUN_ID'] + '/' + os.environ['GITHUB_RUN_ATTEMPT']),
                         ('reviewed_receipt', sha(path)), ('prior Stable', prior), ('Fixed product', obj)]:
            print(f'- {key}: `{val}`', file=f)
        print(f"- Risk: {diff['risk']} ({', '.join(diff['review']) or 'none'}); "
              f"rule rows +{len(diff['added'])}/-{len(diff['removed'])}; "
              f"new retired paths: {len(retired)}; published ID retirements: {len(diff.get('declaredRetirements', {}))}", file=f)
        if retired:
            print('<details><summary>New retired paths and preferred replacements</summary>', file=f)
            print(file=f)
            for path in sorted(retired):
                print(f"- `{path}` → `{now['retiredPaths'][path]}`", file=f)
            print('</details>', file=f)


def check_origin_run(doc, source, workflow_id, run_id, approved_attempt):
    require(doc['status'] == 'completed' and doc['conclusion'] == 'success' and doc['event'] == 'push'
            and doc['workflow_id'] == workflow_id and doc['id'] == run_id
            and doc['path'] == '.github/workflows/check.yml' and doc['head_branch'] == 'main'
            and doc['head_sha'] == source and doc['head_repository']['full_name'] == REPO
            and doc['repository']['full_name'] == REPO, 'not a successful Verify push of this main source')
    attempt = doc['run_attempt']
    require(type(attempt) is int and attempt == approved_attempt, 'invalid Verify attempt')
    return 'release-candidate-' + source + '-' + str(attempt)


def get_package(source, run_id, expected):
    require(re.fullmatch('[1-9][0-9]{0,18}/[1-9][0-9]{0,8}', run_id), 'invalid candidate_run (Run ID/Attempt)')
    run_id, approved_attempt = run_id.split('/')
    require(DIGEST.fullmatch(expected), 'invalid reviewed_receipt')
    base = f'repos/{REPO}/actions/runs/{run_id}'
    run_doc = json.loads(cmd('gh', 'api', base + '/attempts/' + approved_attempt))
    workflow = json.loads(cmd('gh', 'api', f'repos/{REPO}/actions/workflows/check.yml'))
    require(workflow['path'] == '.github/workflows/check.yml' and type(workflow['id']) is int,
            'unexpected Verify workflow identity')
    name = check_origin_run(run_doc, source, workflow['id'], int(run_id), int(approved_attempt))
    pages = json.loads(cmd('gh', 'api', '--paginate', '--slurp', base + '/artifacts?per_page=100'))
    records = [item for page in pages for item in page['artifacts']]
    matches = [a for a in records if a['name'] == name and a['expired'] is False]
    require(len(matches) == 1, 'candidate absent or expired; use the latest successful Verify candidate')
    a = matches[0]
    require(type(a['id']) is int and a['id'] > 0 and 0 < a['size_in_bytes'] <= MAX_PACKAGE + 100_000,
            'candidate download metadata')
    PACKAGE.mkdir(parents=True)
    bundle = PACKAGE / 'download.zip'
    with bundle.open('wb') as f:
        subprocess.run(['gh', 'api', f"repos/{REPO}/actions/artifacts/{a['id']}/zip"], stdout=f, check=True)
    require(bundle.stat().st_size <= MAX_PACKAGE + 100_000, 'download is too large')
    with zipfile.ZipFile(bundle) as z:
        require(len(z.infolist()) == 2 and set(z.namelist()) == {'receipt.json', 'candidate.tar.gz'},
                'unexpected Actions artifact inventory')
        for p in ('receipt.json', 'candidate.tar.gz'):
            entry = z.getinfo(p)
            require(0 < entry.file_size <= (4096 if p == 'receipt.json' else MAX_PACKAGE), 'invalid wrapper entry')
            with z.open(entry) as src, (PACKAGE / p).open('xb') as dst:
                shutil.copyfileobj(src, dst)
    p = PACKAGE / 'receipt.json'
    require(sha(p) == expected, 'receipt does not match owner approval')
    r = parse_receipt(p)
    require(r['source'] == source, 'receipt does not match approved source')
    return r


def unpack(archive, r, dest=Path('.')):
    require(archive.stat().st_size <= MAX_PACKAGE and sha(archive) == r['package_sha256'], 'package mismatch')
    seen = set()
    count = 0
    with tarfile.open(archive, 'r|gz') as tar:
        for e in tar:
            name = e.name
            require(e.isfile() and not e.issparse() and name not in seen and len(seen) < MAX_FILES,
                    'invalid archive member')
            require(name == 'catalog.csv' or (name.startswith('dist/') and legal_path(name)), 'unsafe member path')
            count += e.size
            require(0 <= e.size and count <= MAX_CONTENT, 'archive exceeds extraction limit')
            seen.add(name)
            target = dest / ('.audit/catalog.csv' if name == 'catalog.csv' else name)
            target.parent.mkdir(parents=True, exist_ok=True)
            with tar.extractfile(e) as src, target.open('xb') as dst:
                shutil.copyfileobj(src, dst)
    require('catalog.csv' in seen and 'dist/manifest.json' in seen, 'incomplete archive')


def restore():
    source = os.environ['GITHUB_SHA']
    require(source == cmd('git', 'rev-parse', 'HEAD'), 'wrong checkout')
    r = get_package(source, os.environ['CANDIDATE_RUN'].strip(), os.environ['REVIEWED_RECEIPT'].strip().lower())
    unpack(PACKAGE / 'candidate.tar.gz', r)
    now = verify_files(DIST, r, AUDIT / 'catalog.csv')
    baseline, provenance = read_baseline(r['prior_stable'])
    scope=retirement_digest(json.loads(baseline.read_bytes()),now)
    if scope:
        require(os.getenv('RETIREMENT_APPROVAL')==scope, 'review and approve exact retirement scope')
    require(product_change(json.loads(baseline.read_bytes()), now), 'candidate version did not advance')
    run(sys.executable, 'tests/continuity.py', '--prior', str(baseline))
    run(sys.executable, 'build/report.py', str(provenance), '--prior-manifest', str(baseline), '--gate')
    require(product_objects(source, r['prior_stable'], r['version']) == (r['tree'], r['product']),
            'artifact Git tree or product mismatch')
    p = AUDIT / 'catalog.csv'
    shutil.copyfile(p, 'docs/catalog.csv')
    try:
        run(sys.executable, 'tests/continuity.py', '--catalog')
    finally:
        run('git', 'restore', '--', 'docs/catalog.csv')


def ensure_ref(ref, obj):
    oid = refs().get(ref)
    require(oid is None or oid == obj, 'conflicting ref: ' + ref)
    if oid is None:
        # Empty lease means this invocation may only create, never rewrite, the reference.
        run('git', 'push', f'--force-with-lease={ref}:', 'origin', obj + ':' + ref)
    require(refs().get(ref) == obj, 'ref read-back mismatch: ' + ref)


def release_assets(tag, expected, product, create, *, preflight=False):
    def lookup():
        releases = json.loads(cmd('gh', 'api', '--paginate', '--slurp', f'repos/{REPO}/releases?per_page=100'))
        selected = [r for page in releases for r in page if r['tag_name'] == tag]
        require(len(selected) <= 1, 'ambiguous GitHub Release')
        if selected:
            rel = selected[0]
            require(not rel['draft'] and not rel['prerelease'], 'unexpected release status')
            return rel

    def uploaded(rel):
        assets = [a for a in rel['assets'] if a['name'] == 'catalog.csv'] if rel else []
        require(len(assets) <= 1, 'ambiguous catalog attachment')
        return assets[0] if assets else None

    def poll(read, ready, error):
        for delay in (0, 2, 4, 8, 16, 32):
            time.sleep(delay)
            result = read()
            if ready(result):
                return result
        raise ValueError(error)

    rel = lookup()
    if preflight:
        # Detect denied reads and partial/conflicting retries before creating refs.
        # Recheck all assets after upload as the remote can change meanwhile.
        if rel:
            for name, digest in [('catalog.csv', expected),
                                 ('receipt.json', os.environ['REVIEWED_RECEIPT'].strip().lower())]:
                matches = [item for item in rel['assets'] if item['name'] == name]
                if not matches:
                    continue
                require(len(matches) == 1 and matches[0]['state'] == 'uploaded', 'conflicting asset: ' + name)
                with tempfile.TemporaryDirectory() as tmp:
                    run('gh','release','download',tag,'--repo',REPO,'--pattern',name,'--dir',tmp)
                    require(sha(Path(tmp)/name) == digest, 'existing asset mismatch: ' + name)
        return
    if not rel:
        require(create, 'release not found after Stable changed')
        run('gh', 'release', 'create', tag, '--repo', REPO, '--verify-tag', '--title', 'CGC Rules ' + tag,
            '--notes', 'Fixed https://raw.githubusercontent.com/' + REPO + '/' + product + '/manifest.json')
        rel = poll(lookup, bool, 'release not visible yet; retry the same approval')
    a = uploaded(rel)
    if not a:
        require(create, 'catalog absent after Stable changed')
        run('gh', 'release', 'upload', tag, str(AUDIT / 'catalog.csv'), '--repo', REPO)
    if not a or a['state'] != 'uploaded':
        poll(lambda: uploaded(lookup()), lambda x: bool(x) and x['state'] == 'uploaded',
             'catalog attachment incomplete; retry the same approval')
    with tempfile.TemporaryDirectory() as tmp:
        run('gh', 'release', 'download', tag, '--repo', REPO, '--pattern', 'catalog.csv', '--dir', tmp)
        require(sha(Path(tmp) / 'catalog.csv') == expected, 'downloaded catalog digest mismatch')


    # Preserve the approved, attested receipt beyond Actions artifact expiry.
    local = PACKAGE/'receipt.json'
    require(sha(local) == os.environ['REVIEWED_RECEIPT'].strip().lower(), 'receipt changed before attachment')
    receipts = [a for a in lookup()['assets'] if a['name'] == 'receipt.json']
    require(len(receipts) <= 1, 'ambiguous release receipt')
    if not receipts:
        require(create, 'missing release receipt')
        run('gh','release','upload',tag,str(PACKAGE/'receipt.json'),'--repo',REPO)
    poll(lambda: [a for a in lookup()['assets'] if a['name']=='receipt.json'],
         lambda rows: len(rows)==1 and rows[0]['state']=='uploaded', 'receipt upload incomplete')
    with tempfile.TemporaryDirectory() as tmp:
        run('gh','release','download',tag,'--repo',REPO,'--pattern','receipt.json','--dir',tmp)
        require(sha(Path(tmp)/'receipt.json') == sha(PACKAGE/'receipt.json'), 'release receipt mismatch')

def promote():
    r = parse_receipt(PACKAGE / 'receipt.json')
    require(sha(PACKAGE / 'receipt.json') == os.environ['REVIEWED_RECEIPT'].strip().lower()
            and r['source'] == os.environ['GITHUB_SHA'], 'approval did not bind this receipt')
    verify_files(DIST, r, AUDIT / 'catalog.csv')
    require(product_objects(r['source'], r['prior_stable'], r['version']) == (r['tree'], r['product']),
            'product object mismatch')
    obj, prior, v = (r[k] for k in ('product', 'prior_stable', 'version'))
    candidate, verified, tag, stable = f'refs/heads/candidate-{v}', f'refs/heads/verified-{v}', f'refs/tags/v{v}', 'refs/heads/stable'
    remote = refs()
    if remote.get(stable) != obj:
        require(remote.get('refs/heads/main') == r['source'], 'main moved since this candidate was prepared')
    require(remote.get(stable) in (prior, obj), 'Stable moved independently; prepare again')
    require(all(remote.get(ref) in (None, obj) for ref in (candidate, verified, tag)), 'same-version ref conflict')
    for subject in (DIST / 'manifest.json', PACKAGE / 'receipt.json'):
        run('gh', 'attestation', 'verify', str(subject), '--repo', REPO,
            '--signer-workflow', REPO + '/.github/workflows/release.yml',
            '--source-ref', 'refs/heads/main', '--source-digest', r['source'])
    if remote[stable] == prior:
        run(sys.executable, 'build/upstream.py', '--prior-stable', prior)
        release_assets('v' + v, r['catalog_sha256'], obj, create=False, preflight=True)
        require(sha(PACKAGE/'receipt.json') == os.environ['REVIEWED_RECEIPT'].strip().lower(),
                'receipt changed during preflight')
        ensure_ref(candidate, obj)
        run(sys.executable, 'build/verify.py', obj)
        ensure_ref(verified, obj)
        ensure_ref(tag, obj)
        run(sys.executable, 'build/verify.py', 'v' + v)
        release_assets('v' + v, r['catalog_sha256'], obj, create=True)
        require(refs().get('refs/heads/main') == r['source'], 'main moved before Stable switch')
        # This compare-and-swap is the only write to Stable.
        run('git', 'push', f'--force-with-lease={stable}:{prior}', 'origin', obj + ':' + stable)
    else:
        require(all(remote.get(ref) == obj for ref in (candidate, verified, tag)), 'incomplete published refs; stop')
        release_assets('v' + v, r['catalog_sha256'], obj, create=False)
    require(refs().get(stable) == obj, 'Stable did not point to the approved object')
    print('Stable points to', obj, flush=True)
    for delay in (0, 90, 240):
        time.sleep(delay)
        try:
            run(sys.executable, 'build/verify.py', 'stable')
            return
        except subprocess.CalledProcessError:
            pass
    raise ValueError('Stable already switched; retry this same approval for verification, not a rebuild')


if __name__ == '__main__':
    require(len(sys.argv) == 2 and sys.argv[1] in ('prepare', 'restore', 'promote'), 'invalid promotion stage')
    {'prepare': prepare, 'restore': restore, 'promote': promote}[sys.argv[1]]()
