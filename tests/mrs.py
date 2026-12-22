"""Candidate-only MRS round trips. No writes to the subscription tree."""
import hashlib
import ipaddress
import json
from pathlib import Path
import subprocess
import tempfile

CASES = {
    'domain': ('translate','youtube','mainland-regional','overseas-regional'),
    'ipcidr': ('telegram','chatgpt-voice-ip','netflix-ip-selected','twitter-ip-selected'),
}

def normalized(kind, rows):
    if kind == 'domain':
        return frozenset(rows)
    if kind != 'ipcidr':
        raise ValueError(kind)
    networks = [ipaddress.ip_network(row, strict=True) for row in rows]
    return tuple(tuple(ipaddress.collapse_addresses(n for n in networks if n.version == family))
                 for family in (4,6))

def convert(core, root):
    files = json.loads(Path('dist/manifest.json').read_bytes())['files']
    providers, expected = {}, {}
    for kind, names in CASES.items():
        for name in names:
            source = f'mihomo/{kind}/{name}.yaml'
            raw = Path('dist',source).read_bytes()
            meta = files[source]
            rows = [json.loads(s.strip().removeprefix('- ')) for s in raw.decode().splitlines()[1:]]
            if (not rows or len(rows)!=meta['count'] or meta['format']!=kind or
                    hashlib.sha256(raw).hexdigest()!=meta['sha256']):
                raise ValueError(source)
            target = root/(name+'.mrs')
            decoded = root/(name+'.txt')
            for fmt, src, dst in [('yaml',Path('dist',source),target),('mrs',target,decoded)]:
                subprocess.run([str(core),'convert-ruleset',kind,fmt,str(src),str(dst)],
                               timeout=40,check=True)
            actual = decoded.read_text().splitlines()
            if normalized(kind,rows)!=normalized(kind,actual):
                raise ValueError(('MRS scope changed',source))
            providers[name] = dict(type='file',format='mrs',behavior=kind,path=target.name)
            expected[name] = dict(path=target.name,count=meta["count"],decodedCount=len(actual),
                                  yamlBytes=len(raw),mrsBytes=target.stat().st_size,
                                  sha256=hashlib.sha256(target.read_bytes()).hexdigest())
    cfg = dict(port=0,**{'rule-providers':providers},
               rules=[f'RULE-SET,{name},DIRECT' for name in providers]+['MATCH,REJECT'])
    (root/'config.yaml').write_text(json.dumps(cfg))
    subprocess.run([str(core),'-d',str(root),'-t'],timeout=40,check=True)
    return expected

def verify(core, runtime_batch, dest):
    with tempfile.TemporaryDirectory(prefix='cgc-mrs-') as folder:
        root=Path(folder)
        expected=convert(core,root)
        diag={'phase':'mrs','expected':expected}
        runtime_batch(core,root,diag,expected,dest)
        Path('.audit/mrs.json').write_text(json.dumps(expected))
        print('MRS round-trip, config and runtime ruleCount passed:',len(expected))
