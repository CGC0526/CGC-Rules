"""Alpha 3 static triage for one exact addition at a time. Never authorizes publication."""
import json,sys
from pathlib import Path
from .catalog import PILOT
from .trace import trace,b
from .impact import closure

def roster():
    def read(name):return Path(__file__).with_name(name+'.txt').read_text().splitlines()
    prior=set(PILOT).union(*(read(x) for x in ('second','third','fourth')))
    ids=read('fifth')
    b.check(len(prior)==51 and len(set(ids))==len(ids)==20 and prior.isdisjoint(ids),'batch overlap')
    return ids

def classify(action,kind,verified,covered,displaced):
    if action!='add' or kind!='DOMAIN':return 'hold-scope'
    if verified is not True:return 'hold-evidence'
    if covered:return 'already-covered'
    if displaced:return 'hold-priority'
    return 'manual-review'

def run(root,path):
    m=b.replay(root)[0]
    services=m['services']
    ids=roster()
    for k in ids:
        v=services[k]
        b.check(v['count']==1 and not v.get('portalProof') and set(v['recommended'])==b.CLIENTS,k)
    order=json.loads(Path('profiles/order.json').read_bytes())
    b.check(b.digest(json.dumps(order).encode())=='21d50c4b92ae7dbc6cfee789ac472e31c6ee2779f616a431349f609037cfcd42','order')
    items=json.loads(path.read_bytes())
    hosts={t for r in items for t in b.tails(r['host'])}
    idx=b.index(root,m,hosts)
    result=[]
    for r in items:
        k,h=r['id'],r['host']
        b.check(k in services and 'members' not in services[k] and h==h.lower().rstrip('.'),k)
        before=[trace(idx,c,h,order) for c in sorted(b.CLIENTS)]
        covered=any(k in t['ranked']+t['outside'] for t in before)
        displaced=any(t['first'] is not None and t['first']!=k for t in before)
        status=classify(r['action'],r['kind'],r.get('verified') and bool(r.get('evidence')),covered,displaced)
        result.append(dict(id=k,host=h,status=status,current=before,
                           possibleGroups=sorted(closure(services,k)-{k}),publish=False))
    return result
if __name__=='__main__':print(json.dumps(run(*map(Path,sys.argv[1:])),indent=2))
