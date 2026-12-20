"""Bidirectional comparison of reviewed selector samples against compiled outputs."""
import argparse
import hashlib
import ipaddress
import json
from bisect import bisect_right
from collections import Counter
from pathlib import Path
if __package__:
    from .coverage_map import CLIENTS, Index, EXACT, SUFFIX
else:
    from coverage_map import CLIENTS, Index, EXACT, SUFFIX


class Scope:
    def __init__(self, rows):
        self.domains=set()
        self.nets={4:set(),6:set()}
        self.skipped=Counter()
        for t,v in rows:
            if t in (EXACT,SUFFIX) and ',' not in v and v:
                self.domains.add((t,v.lower()))
            elif t in ('IP-CIDR','IP-CIDR6') and ',' not in v:
                n=ipaddress.ip_network(v)
                if (t=='IP-CIDR6') != (n.version==6):
                    raise ValueError('network family mismatch')
                self.nets[n.version].add(n)
            else:
                self.skipped[t]+=1
        self.index=Index()
        self.index.add(0,'scope',self.domains)
        self.intervals={}
        for family,networks in self.nets.items():
            merged=[]
            for n in sorted(networks):
                start,end=int(n.network_address),int(n.broadcast_address)
                if merged and start<=merged[-1][1]+1:
                    merged[-1][1]=max(end,merged[-1][1])
                else:
                    merged.append([start,end])
            self.intervals[family]=([a for a,b in merged],[b for a,b in merged])

    def network(self,n):
        starts,ends=self.intervals[n.version]
        lo,hi=int(n.network_address),int(n.broadcast_address)
        i=bisect_right(starts,lo)-1
        if i>=0 and ends[i]>=hi:
            return 'covered'
        if (i>=0 and ends[i]>=lo) or (i+1<len(starts) and starts[i+1]<=hi):
            return 'partial'
        return 'absent'


def count(items):
    c=Counter(items)
    return {key:c[key] for key in ('covered','partial','absent')}


def direction(source,target):
    return dict(domain=count(target.index.classify(r)[0] for r in source.domains),
                ipv4=count(target.network(n) for n in source.nets[4]),
                ipv6=count(target.network(n) for n in source.nets[6]),
                excludedInput=dict(source.skipped),excludedTarget=dict(target.skipped))


def both(reference,candidate):
    return dict(referenceInCandidate=direction(reference,candidate),
                candidateInReference=direction(candidate,reference))


def rows_for(root,path,meta):
    raw=(root/path).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=meta['sha256']:
        raise ValueError('manifest mismatch '+path)
    lines=raw.decode('utf-8-sig').splitlines()
    if path.endswith('.yaml'):
        if not lines or lines.pop(0)!='payload:':
            raise ValueError(path)
        lines=[json.loads(x[4:]) if x.startswith('  - "') else 'UNPARSED,' for x in lines]
    for line in lines:
        if line and not line.startswith(('#',';','//')):
            t,_,v=line.partition(',')
            yield t,v


def assess(root,key,client,sample):
    m=json.loads((root/'manifest.json').read_bytes())
    files={d['id']:(p,d) for p,d in m['files'].items() if d.get('client')==client
           and d.get('format') in ('combined','classical')}
    if key not in files or m['services'][key].get('bulk',{}).get('variant')=='remainder':
        raise ValueError('choose an independent ID supported by this client')
    reference=Scope(sample)
    if not reference.domains and not any(reference.nets.values()):
        raise ValueError('no comparable selectors')
    single=Scope(rows_for(root,*files[key]))
    inventory=Scope(r for p,d in files.values() for r in rows_for(root,p,d))
    return dict(version=m['version'],client=client,id=key,standalonePath=files[key][0],
                scope='static comparable selectors in this client only; no DNS or policy inference',
                standalone=both(reference,single),repository=both(reference,inventory),
                device=dict(status='unverified',hits=None))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('id')
    p.add_argument('reference',type=Path,help='local JSON array of [type,value] pairs')
    p.add_argument('--client',choices=CLIENTS,required=True)
    args=p.parse_args()
    print(json.dumps(assess(Path('dist'),args.id,args.client,json.loads(args.reference.read_bytes())),indent=2))
