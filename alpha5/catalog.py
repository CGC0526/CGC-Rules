"""Offline, versioned sidecar for the approved 4.2 release."""
import json, sys
from collections import defaultdict
from pathlib import Path
from .baseline import replay, PIN, check

PILOT={'apple-account':['auth'],'openai':['auth','api','upload','realtime'],
       'testflight':['entry','invitation','download','update'],
       'google-news':['entry','media','redirect'],'youtube-music':['entry','auth','media']}
FIELDS=('ownership','evidence','standalone','repository','ordered','device')
def validate(card):
    check(card['manifest']==PIN and card['schema']==1,'wrong baseline')
    check(bool(card['outputs']) and len(card['outputs'])==len(set(card['outputs'])),'outputs')
    check(set(card['capabilities'])==set(PILOT.get(card['id'],[])),'capability inventory')
    for status in card['capabilities'].values():
        check(status==dict.fromkeys(FIELDS,'unknown'),'no verified business evidence imported')

def generate(root,dest):
    root=root.resolve()
    dest=dest.resolve()
    check(dest!=root and root not in dest.parents,'cannot write inside Fixed')
    m,paths,inputs,evidence,reuse=replay(root)
    load=lambda p:json.loads((root/p).read_bytes())
    refs=load('overrides/evidence.json')
    network=load('sources/network-lock.json')
    locks=load('sources/lock.json')['hashes']
    geo=load('sources/compat/geox-primary.json')
    comparisons=set(geo['geosite']['comparison'])|set(geo['geoip']['entries'])
    prov=defaultdict(list)
    for r in load('provenance.json'):prov[r['owner']].append(r)
    services=m['services']
    members={k:v['members'] for k,v in services.items() if 'members' in v}
    parents=defaultdict(set)
    for k,ids in members.items():
        for i in ids:
            check(i in prov,(k,i))
            parents[i].add(k)
    cards=[]; reverse=defaultdict(set)
    for k,v in sorted(services.items()):
        kind='group' if k in members else 'special' if k in inputs else 'service'
        origins=[]
        for source,version in sorted(evidence[k]):
            path='sources/'+('' if source.endswith('.txt') else 'data/')+source
            item=dict(key=source,version=version,refs=refs.get(source,[]))
            if source.startswith('@') and source[1:] in network:
                row=network[source[1:]]
                item.update(pin=row['sha256'],path=row['path'])
            elif path in locks:item.update(pin=locks[path],path=path)
            check(item.get('pin') or item['refs'],(k,source))
            origins.append(item)
            reverse['key:'+source].add(k)
        for p in inputs.get(k,[]):reverse['file:'+p].add(k)
        if k in comparisons:reverse['comparison:geox'].add(k)
        if kind=='service':
            check(len(prov[k])==v['count'] and set(v['profile']['parents'])==parents[k],k)
        card=dict(schema=1,manifest=PIN,id=k,name=v['displayName'],kind=kind,count=v['count'],
                  origins=origins,inputs=inputs.get(k,[]),members=members.get(k,[]),
                  parents=sorted(parents[k]),outputs=sorted(paths[k]),
                  capabilities={a:dict.fromkeys(FIELDS,'unknown') for a in PILOT.get(k,[])})
        validate(card)
        cards.append(card)
    for key,p in reuse.items():
        reverse['reuse:'+key].add(m['files'][p]['id'])
    impact={}
    for key,ids in sorted(reverse.items()):
        groups=set().union(*(parents[i] for i in ids))
        affected=sorted({p for i in ids|groups for p in paths[i]})
        impact[key]=dict(direct=sorted(ids),groups=sorted(groups),outputs=affected)
    check(len(cards)==1684 and len(prov)==1515 and len(members)==83,'inventory')
    dest.mkdir(parents=True,exist_ok=False)
    def write(name,obj):
        (dest/name).write_text(json.dumps(obj,ensure_ascii=False,sort_keys=True,indent=1)+'\n',encoding='utf8')
    write('cards.json',cards)
    write('impact.json',dict(manifest=PIN,advisoryOnly=True,roots=impact))
    write('pilot.json',[dict(c,selectors=prov[c['id']]) for c in cards if c['id'] in PILOT])
    print('cards',len(cards),'impact roots',len(impact),'pilot',len(PILOT))
if __name__=='__main__':generate(Path(sys.argv[1]),Path(sys.argv[2]))
