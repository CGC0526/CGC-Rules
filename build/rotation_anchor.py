"""Authenticate published evidence independently of candidate-controlled metadata."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

SEED = '0275f7935272c4461bceb63073bc3cf608b96d50'
PRODUCT = 'f627e64fe6c576cecb75e1fb03ad3e58585b74b3'
RECEIPT = 'b0e474de1bda1f895469dfb559181eb24898c1af652dfe7776da18385fa2955f'
GRAPH_HASH = '5f405b49df8b1f86b93cb211acf4d8b9e969c9e7e791771ae78f876e4e22d5c1'
REPO = 'CGC0526/CGC-Rules'


def require(ok):
    if not ok:
        raise ValueError('untrusted published rotation anchor')


def raw(*args):
    return subprocess.check_output(['git','--no-replace-objects',*args])


def digest(data):
    return hashlib.sha256(data).hexdigest()


def graph(ref, paths):
    # Bind the entire engineering tree except the separately validated inputs.
    h = hashlib.sha256()
    seen = set()
    for row in raw('ls-tree','-rz','--full-tree',ref).split(b'\0')[:-1]:
        meta, name = row.split(b'\t',1)
        path = name.decode()
        if path in paths or path == 'VERSION':
            require(meta.startswith(b'100644 blob '))
            seen.add(path)
            continue
        if path == 'build/rotation_anchor.py':
            require(meta.startswith(b'100644 blob '))
            data, count = re.subn(rb"(?m)^GRAPH_HASH = '[0-9a-f]{64}'$", b'GRAPH_HASH', raw('show',ref+':'+path))
            require(count == 1)
            row = name+b' '+digest(data).encode()
        h.update(row+b'\0')
    require(seen == paths | {'VERSION'})
    return h.hexdigest()


def authenticate(old, prior, version, manifest):
    import promotion as p
    refs = p.refs()
    tag = 'v'+version
    for ref in ('refs/heads/stable','refs/tags/'+tag,'refs/heads/candidate-'+version,'refs/heads/verified-'+version):
        require(refs.get(ref) == prior)
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)/'receipt.json'
        if prior == PRODUCT:
            require(old == SEED)
            path.write_bytes(raw('show','HEAD:docs/v503-receipt.json'))
            require(digest(path.read_bytes()) == RECEIPT)
        else:
            require(old != SEED)
            env = dict(os.environ)
            if not env.get('GH_TOKEN'):
                env['GH_TOKEN'] = env.get('CGC_UPSTREAM_API_TOKEN','')
            def gh(*args):
                subprocess.run(['gh',*args,'--repo',REPO],env=env,check=True,timeout=90)
            gh('release','download',tag,'--pattern','receipt.json','--dir',tmp)
            (Path(tmp)/'manifest.json').write_bytes(manifest)
            for file in (path,Path(tmp)/'manifest.json'):
                gh('attestation','verify',str(file),'--signer-workflow',REPO+'/.github/workflows/release.yml',
                   '--source-ref','refs/heads/main','--source-digest',old)
        r = p.parse_receipt(path)
        require(path.read_bytes() == (json.dumps(r,sort_keys=True,indent=2)+'\n').encode())
        require((r['source'],r['product'],r['version'],r['manifest_sha256']) ==
                (old,prior,version,digest(manifest)))
        header = raw('cat-file','commit',prior).split(b'\n\n',1)[0].splitlines()
        require(header[:2] == [('tree '+r['tree']).encode(),('parent '+r['prior_stable']).encode()])
        require(len([l for l in header if l.startswith(b'parent ')]) == 1)
        return digest(path.read_bytes())


def check(old, current, prior, paths):
    require(not raw('replace','-l').strip())
    require(raw('rev-parse','HEAD').decode().strip() == current)
    require(graph(current,paths) == GRAPH_HASH)
    if prior != PRODUCT:
        require(graph(old,paths) == GRAPH_HASH)
    manifest = raw('show',prior+':manifest.json')
    doc = json.loads(manifest)
    version = doc['version']
    require(doc['source'] == old and re.fullmatch(r'5\.0\.(0|[1-9][0-9]*)',version))
    require(raw('show',old+':VERSION') == (version+'\n').encode())
    next_version = '5.0.'+str(int(version.split('.')[-1])+1)
    require(raw('show',current+':VERSION') in ((v+'\n').encode() for v in (version,next_version)))
    return authenticate(old,prior,version,manifest)
