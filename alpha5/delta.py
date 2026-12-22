"""Isolated exact additions using original aggregate reduction and format compiler."""
import json,sys
from collections import defaultdict,Counter
from pathlib import Path
from .trace import b,trace
from .baseline import formats,reduce_group
from .impact import closure

def only_inserted(old,new,expected):
    """Require byte-exact old ordering after removing new complete lines."""
    a=old.splitlines(keepends=True);z=new.splitlines(keepends=True)
    adds=Counter(z)-Counter(a)
    b.check(adds==Counter(expected) and all(v==1 for v in adds.values()),'unexpected insertions')
    b.check([v for v in z if v not in adds]==a,'deleted or reordered')
    return sorted(adds)

def run(root,inputs,out):
    b.check(root.resolve()!=out.resolve() and root.resolve() not in out.resolve().parents,'inside Fixed')
    m,paths,special,_,_=b.replay(root)
    services=m['services']
    rows=defaultdict(list)
    for x in json.loads((root/'provenance.json').read_bytes()):
        rows[x['owner']].append((x['type'],x['value']))
    proposals=json.loads(inputs.read_bytes())
    b.check(isinstance(proposals,list) and proposals,'empty candidate set')
    trial={}
    byid=defaultdict(set)
    controls=set()
    for x in proposals:
        k,h=x['id'],x['host']
        b.check(k in services and k in rows and k not in special and 'members' not in services[k]
                and h not in trial and h==h.lower() and not h.endswith('.'),(k,h))
        trace(({},{}),'Surge',h,[])
        trial[h]=k
        controls.update(['sub.'+h,'not'+h,h+'.invalid',h.split('.',1)[1]])
        for g in closure(services,k):byid[g].add(h)
    b.check(not set(trial)&controls,'candidate/control overlap')
    order=json.loads(Path('profiles/order.json').read_bytes())
    b.check(b.digest(json.dumps(order).encode())=='21d50c4b92ae7dbc6cfee789ac472e31c6ee2779f616a431349f609037cfcd42','order')
    idx=b.index(root,m,{t for h in set(trial)|controls for t in b.tails(h)})
    traces=[]
    for c in sorted(b.CLIENTS):
        for h in sorted(set(trial)|controls):
            before=trace(idx,c,h,order)
            after=trace(idx,c,h,order,trial)
            if h in trial:
                b.check(not before['ranked'] and not before['outside'] and after['first']==trial[h],(c,h))
            else:b.check(before==after,(c,h))
            traces.append(dict(**before,trialFirst=after['first']))
    for h,k in trial.items():rows[k].append(('DOMAIN',h))
    counts={};changes={};seen=set()
    for k,v in services.items():
        if k in special:continue
        rules=list(reduce_group([r for i in v['members'] for r in rows[i]])) if 'members' in v else rows[k]
        hset=byid.get(k,set())
        b.check(len(rules)==v['count']+len(hset),(k,len(rules),v['count'],len(hset)))
        if hset:counts[k]=[v['count'],len(rules)]
        for c,fmt,part,body in formats(rules):
            yaml=c in ('Stash','mihomo')
            p=f'{c}/{fmt}/{k}.'+('yaml' if yaml else 'list')
            b.check(p in paths[k] and p not in seen,p);seen.add(p)
            sha=b.digest(body.encode());old=m['files'][p]['sha256']
            if sha==old:continue
            b.check(hset and fmt not in ('ip','ipcidr'),p)
            labels=[h if fmt=='domain' else 'DOMAIN,'+h for h in hset]
            labels=[('  - '+json.dumps(x) if yaml else x)+'\n' for x in labels]
            inserted=only_inserted((root/p).read_bytes().decode(),body,labels)
            changes[p]=dict(before=old,after=sha,added=inserted,recommended=v['recommended'][c]==fmt)
    b.check(seen=={p for k in paths if k not in special for p in paths[k]},'ordinary inventory')
    b.check(set(counts)==set(byid) and sum(x['recommended'] for x in changes.values())==5*len(byid),'scope')
    canonical=len(changes)
    for p,q in m['shortPaths'].items():
        if p in changes:
            b.check(q not in changes and m['files'][q]['sha256']==changes[p]['before'],q)
            changes[q]=dict(changes[p],aliasOf=p,recommended=False)
    data=dict(manifest=b.PIN,counts=counts,checked=len(seen),canonical=canonical,
        aliases=len(changes)-canonical,changes=changes,traces=traces,publish=False)
    out.mkdir(parents=True)
    (out/'delta.json').write_text(json.dumps(data,indent=2)+'\n')
    print(counts,len(changes),canonical,len(traces))
if __name__=='__main__':run(*map(Path,sys.argv[1:]))
