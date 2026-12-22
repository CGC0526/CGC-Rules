"""Read-only v4.2.0 replay. Run from repository root with python -m alpha5.baseline FIXED."""
import sys, json, hashlib
from pathlib import Path
from collections import defaultdict
from build import compat, native
from build.compile import formats, reduce_group

PIN='9bea78b4124811fb66585cf41e508877aeca9f8007ad76f9bffee70c2eb06eea'
def check(ok,key):
    if not ok: raise ValueError(str(key))

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def replay(root):
    raw=(root/'manifest.json').read_bytes()
    check(digest(raw)==PIN,'unexpected release')
    m=json.loads(raw)
    files=m['files']
    services=m['services']
    def read(path):
        data=(root/path).read_bytes()
        check(digest(data)==files[path]['sha256'] and len(data)==files[path]['bytes'],path)
        return data
    paths=defaultdict(list)
    for p,v in files.items():
        read(p)
        if v.get('client'):paths[v['id']].append(p)
    for p,q in m['shortPaths'].items():
        check(files[p]['sha256']==files[q]['sha256'],q)
    rendered={}
    def emit(k,c,fmt,raw):
        ext='yaml' if c in ('Stash','mihomo') else 'list'
        p=f'{c}/{fmt}/{k}.{ext}'
        check(p not in rendered and files[p]['id']==k and read(p)==raw,p)
        rendered[p]=digest(raw)
    rows=defaultdict(list)
    evidence=defaultdict(set)
    for x in json.loads(read('provenance.json')):
        check(not x['options'],x['owner'])
        rows[x['owner']].append((x['type'],x['value']))
        evidence[x['owner']].add((x['source'],x['version']))
    locks=json.loads(read('sources/compat/lock.json'))
    inputs={}
    for k,v in services.items():
        if k in locks:
            p='sources/compat/data/'+k+'.txt'
            data=read(p)
            check(digest(data)==locks[k]['sha256'],p)
            inputs[k]=[p,'sources/compat/lock.json']
            _,rules=compat.parse(data,locks[k]['ruleType'])
            for c,t,b in compat.forms(locks[k],data,rules):emit(k,c,t,b)
            continue
        if k=='sukka-reject-ip':
            p='sources/native/sukka-reject-ip.txt'
            inputs[k]=[p,'sources/native/lock.json']
            data=read(p)
            lines,_=native.parse(data)
            yaml=('payload:\n'+''.join('  - "'+x+'"\n' for x in lines)).encode()
            for c,t in [('Surge','combined'),('Surge','ip'),('Loon','combined'),('Loon','ip'),('Shadowrocket','combined'),('Stash','classical'),('mihomo','classical')]:
                emit(k,c,t,yaml if t=='classical' else data)
            continue
        if k=='ads-hagezi-light':
            p='sources/bulk/hagezi-light.txt'
            inputs[k]=[p,'sources/bulk/lock.json']
            r=[('DOMAIN',v) for v in read(p).decode().splitlines() if v and not v.startswith('#')]
        elif k in ('mainland-regional','overseas-regional'):
            p=f'sources/region-fallback/{k}.tsv'
            inputs[k]=[p,'sources/region-fallback/lock.json']
            r=[]
            for line in read(p).decode().splitlines():
                t,value,_=line.split('\t')
                check(t in ('full','domain'),t)
                r.append(('DOMAIN' if t=='full' else 'DOMAIN-SUFFIX',value))
            if k=='mainland-regional':
                p='sources/region-fallback/mainland-dnsmasq.tsv'
                inputs[k].append(p)
                r.extend(('DOMAIN-SUFFIX',x) for x in read(p).decode().splitlines())
        elif 'members' in v:
            r=list(reduce_group([row for member in v['members'] for row in rows[member]]))
        else:r=rows[k]
        check(len(r)==v['count'],k)
        for c,t,_,text in formats(r):emit(k,c,t,text.encode())
    expected={p for p,v in files.items() if v.get('client')}
    check(set(rendered)==expected,sorted(expected-set(rendered))[:5])
    reuse={k:v['reusePath'] for k,v in locks.items() if v['reusePath']}
    check(set(reuse.values())<=expected,'unknown reuse')
    print('verified',len(files),'rendered',len(rendered),'special',sum(len(paths[k]) for k in inputs),file=sys.stderr)
    return m,paths,inputs,evidence,reuse

if __name__=='__main__':replay(Path(sys.argv[1]))
