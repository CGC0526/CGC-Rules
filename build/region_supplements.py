"""Independent reviewed exact regional selectors; never modify pinned upstream rows."""
import datetime,json,re
from pathlib import Path
from urllib.parse import urlsplit

REGISTRY=Path('overrides/region-exact-additions.json')
KEYS={'type','host','owner','region','ownerRoot','evidenceId','reviewed','proof','basis','scope','status'}

def read_registry():
    from build.compile import need
    if not REGISTRY.exists():
        return None,[]
    raw=REGISTRY.read_text()
    payload=json.loads(raw)
    need(set(payload)=={'schema','entries'} and payload['schema']==1
         and isinstance(payload['entries'],list),'regional supplement schema')
    return raw,payload['entries']

def validate(core,sets,entries):
    from build.compile import host,need
    from build.region_fallback import SHARED,tails
    from build.coverage_map import Index
    indexes={}
    for region,(_,_,rows) in sets.items():
        idx=Index();idx.add(0,region,rows);indexes[region]=idx
    seen=set();ids=set()
    added={k:[] for k in sets}
    for item in entries:
        need(isinstance(item,dict) and set(item)==KEYS,'regional supplement entry schema')
        h,owner,region,anchor,eid=(item[k] for k in ('host','owner','region','ownerRoot','evidenceId'))
        need(item['type']=='DOMAIN' and item['status']=='reviewed-dev' and item['scope']=='independent-exact-regional',
             ('regional supplement exact only',h))
        need(isinstance(h,str) and '.' in h and host(h)==h and h not in seen,('invalid or duplicate exact',h))
        need(isinstance(anchor,str) and '.' in anchor and host(anchor)==anchor and h!=anchor,('invalid owner root',h))
        need(region in sets and owner in core and ('DOMAIN',h) in core[owner]
             and ('DOMAIN-SUFFIX',anchor) in core[owner],('owner evidence missing',h))
        need(all(idx.classify(('DOMAIN',h))[0]=='absent' for idx in indexes.values()),('existing region match',h))
        need(all(idx.classify(('DOMAIN-SUFFIX',anchor))[0]==('covered' if k==region else 'absent')
                 for k,idx in indexes.items()),('owner root region ambiguous',h))
        need(not set(tails(h)) & set(SHARED),('shared namespace',h))
        need(isinstance(eid,str) and re.fullmatch(r'[A-Z0-9][A-Z0-9-]{3,79}',eid) and eid not in ids,('regional evidence ID',h))
        need(datetime.date.fromisoformat(item['reviewed']).isoformat()==item['reviewed'],('review date',h))
        need(isinstance(item['basis'],str) and item['basis'].strip(),('missing regional basis',h))
        proof=item['proof']
        need(isinstance(proof,list) and len(set(proof))==len(proof)>=2,('independent evidence references',h))
        for url in proof:
            p=urlsplit(url)
            need(p.scheme=='https' and p.hostname and not p.username and not p.password and not p.fragment
                 and not any(ch.isspace() for ch in url),('unsafe evidence URL',h))
        seen.add(h);ids.add(eid);added[region].append(('DOMAIN',h))
    return {k:sorted(v) for k,v in added.items()}
