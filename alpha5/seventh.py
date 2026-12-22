"""B7 static intake, full B6R manifest verification and replay."""
import copy,json,sys,zipfile
from collections import defaultdict
from pathlib import Path
from . import fifth,delta
from .sixth import readcsv,reconstruct_metadata
from .trace import b,trace
from .impact import closure

META='10-build-input/'
def verify_combined(root,archive,out):
    delta.run(root,Path(__file__).with_name('combined-trial.json'),out/'combined-replay')
    compiled=json.loads((out/'combined-replay/delta.json').read_bytes())
    m=b.replay(root)[0]
    trial={x['host']:x['id'] for x in json.loads(Path(__file__).with_name('combined-trial.json').read_bytes())}
    with zipfile.ZipFile(archive) as z:
        a=readcsv(z,'10a-B6R-01-编译差异.csv')
        samples=readcsv(z,'10b-B6R-01-静态回归.csv')
        baseline_raw=z.read(META+'baseline-original-manifest.json')
        candidate_raw=z.read(META+'candidate-original-manifest.json')
        extra_raw=z.read(META+'candidate/overrides/exact-additions.json')
        extras=json.loads(extra_raw)
        services=json.loads(z.read(META+'manifest-service-delta.json'))
        checks={}
        for l in z.read(META+'input-sha256.txt').decode('utf-8-sig').splitlines():
            sha,p=l.split('  ',1)
            raw=Path(p).read_bytes() if p=='build/compile.py' else z.read(META+'candidate/'+p)
            b.check(b.digest(raw)==sha,p)
            checks[p]=sha
    b.check(set(checks)=={'build/compile.py','overrides/evidence.json','overrides/exact-additions.json','tests/standalone.json'},'input registry')
    b.check({x['host']:k for k,v in extras.items() for x in v}==trial,'trial inputs')
    before=json.loads(baseline_raw);after=json.loads(candidate_raw)
    b.check(dict(before,generated=m['generated'])==m,'independent baseline')
    b.check(set(services)==set(compiled['counts']),'service scope')
    data=reconstruct_metadata(root,m,extras,compiled,services,raw_files=True)
    changed={x['path']:x for x in a}
    b.check(len(a)==len(changed)==112 and set(changed)==set(compiled['changes'])|set(data)|{'manifest.json'},'diff inventory')
    expected=copy.deepcopy(before)
    for path,r in compiled['changes'].items():
        old=before['files'][path]
        item=changed[path]
        b.check(item['class']==('alias' if 'aliasOf' in r else 'canonical') and
                item['baseline_sha256']==r['before']==old['sha256'] and item['candidate_sha256']==r['after'],path)
        expected['files'][path]=dict(old,sha256=r['after'],bytes=old['bytes']+sum(len(s.encode()) for s in r['added']))
        if 'count' in old:expected['files'][path]['count']=old['count']+len(r['added'])
    for path,raw in data.items():
        item=changed[path];old=before['files'][path]
        sha=b.digest(raw)
        b.check(item['class']=='metadata' and item['baseline_sha256']==old['sha256'] and item['candidate_sha256']==sha,path)
        expected['files'][path]=dict(old,bytes=len(raw),sha256=sha)
    for k,(old,new) in services.items():
        b.check(old==m['services'][k],k)
        expected['services'][k]=new
    expected['generated']=after['generated']
    b.check(expected==after,'full candidate manifest')
    b.check((json.dumps(expected,ensure_ascii=False,sort_keys=True,indent=1)+'\n').encode()==candidate_raw,'candidate manifest bytes')
    b.check(changed['manifest.json']['baseline_sha256']==b.digest(baseline_raw) and
            changed['manifest.json']['candidate_sha256']==b.digest(candidate_raw),'reported manifest digest')
    order=json.loads(Path('profiles/order.json').read_bytes())
    idx=b.index(root,m,{t for r in samples for t in b.tails(r['host'])})
    seen=defaultdict(set)
    for r in samples:
        c,h,k=r['client'],r['host'],r['id']
        t=trace(idx,c,h,order)
        old=set(t['ranked']+t['outside'])
        new=old|closure(m['services'],trial[h]) if h in trial else old
        first=next((x for x in order if x in new),'none')
        b.check((str(k in old),str(k in new),'|'.join(sorted(old)),'|'.join(sorted(new)),t['first'] or 'none',first)==
            tuple(r[x] for x in ('before_standalone','after_standalone','before_full','after_full','before_ref_first','after_ref_first')),(k,c,h))
        q=(k,h,r['class'])
        b.check(r['device']=='unknown' and c not in seen[q],q)
        seen[q].add(c)
    b.check(len(samples)==440 and all(x==b.CLIENTS for x in seen.values()),'sample inventory')
    receipt=dict(subscriptions=len(compiled['changes']),metadata=len(data),manifestSha256=b.digest(candidate_raw),
                 cases=len(samples),publish=False,checks=checks)
    (out/'combined-receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print('combined',receipt)
    return after

def run(root,archive,compare,out):
    fifth.run(root,archive,compare,out,'seventh',24,22)
    verify_combined(root,archive,out)
if __name__=='__main__':run(*map(Path,sys.argv[1:]))
