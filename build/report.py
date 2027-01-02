"""Summarize candidate risk without using a raw rule count as an approval."""
import argparse,hashlib,json,os,sys
from pathlib import Path as P
sys.path.insert(0,str(P(__file__).resolve().parent.parent))
from build.retire import require,unique_json,validate_release_transition

def manifest_provenance(manifest,path):
    raw=path.read_bytes()
    expected=manifest['files'].get('provenance.json',{})
    require(len(raw)==expected.get('bytes') and hashlib.sha256(raw).hexdigest()==expected.get('sha256'),
            (str(path),'provenance bytes do not match its manifest'))
    return unique_json(raw)

def relative_order(old,new):
    """Compare relative order of shared IDs, not numeric rank shifts from inserts."""
    common={k for k in old.keys()&new.keys() if 'profile' in old[k] and 'profile' in new[k]}
    a=sorted(common,key=lambda k:old[k]['profile']['priority'])
    b=sorted(common,key=lambda k:new[k]['profile']['priority'])
    pos={k:i for i,k in enumerate(b)}
    inversions=[(x,y) for i,x in enumerate(a) for y in a[i+1:] if pos[x]>pos[y]] if a!=b else []
    return dict(rankShiftCount=sum(old[k]['profile']['priority']!=new[k]['profile']['priority'] for k in common),
                relativeOrderChanged=sorted({k for pair in inversions for k in pair}),
                relativeInversionCount=len(inversions),
                formerIntersectingInversions=sorted([list(pair) for pair in inversions if any(x[0]==pair[1] for x in old[pair[0]]['profile'].get('before',[])) or any(x[0]==pair[0] for x in old[pair[1]]['profile'].get('before',[]))]))

def analyze(older,newer):
    def keyed(ds):return {(r['owner'],r['type'],r['value']) for r in ds}
    before,after=keyed(older),keyed(newer)
    removed=sorted(before-after);added=sorted(after-before)
    changes={'added':added,'removed':removed,'review':[]}
    if removed:changes['review'].append('deletion or transfer')
    if any(t in ('DOMAIN-SUFFIX','IP-CIDR','IP-CIDR6') for k,t,v in added):changes['review'].append('suffix or network growth')
    if len(added)+len(removed)>max(20,len(before)//10):changes['review'].append('large delta')
    lost={k for k,_,_ in before}-{k for k,_,_ in after}
    if lost:
        changes['removedProvenanceOwners']=sorted(lost)
        changes['review'].append('retired service')
    return changes
def client_delta(before,after,fetch):
    """Changed payloads only. Line counts measure emitted rows, not coverage."""
    from collections import Counter
    def describe(m,path):
        row=m['files'].get(path)
        if not row:return None
        original=row.get('aliasOf',path)
        owner=m['files'][original]
        if not owner.get('client'):return None
        require(row['sha256']==owner['sha256'] and row['bytes']==owner['bytes'],('alias mismatch',path))
        return dict(id=owner['id'],client=owner['client'],format=owner['format'],
                    canonical=original,sha256=row['sha256'],count=owner.get('count'))
    def lines(side,path,desc):
        if not desc:return Counter()
        data=fetch(side,path)
        require(hashlib.sha256(data).hexdigest()==desc['sha256'],('payload hash',path))
        return Counter(s.strip() for s in data.decode('utf8').splitlines()
                       if s.strip() and s.strip()!='payload:' and not s.lstrip().startswith('#'))
    changes=[]
    other=[]
    for path in sorted(before['files'].keys()|after['files'].keys()):
        a,b=describe(before,path),describe(after,path)
        if a==b:
            if a is None and before['files'].get(path)!=after['files'].get(path):other.append(path)
            continue
        x,y=lines('old',path,a),lines('new',path,b)
        changes.append(dict(path=path,old=a,new=b,
            action='add' if not a else 'delete' if not b else 'modify',
            addedRows=sum((y-x).values()),removedRows=sum((x-y).values()),
            retirement=after.get('retiredPaths',{}).get(path)))
    return dict(schema=1,previousSource=before['source'],source=after['source'],
                paths=changes,nonClientChanges=other,
                provenance=[m['files']['provenance.json']['sha256'] for m in (before,after)])


def main(argv=None):
    parser=argparse.ArgumentParser()
    parser.add_argument('prior_provenance',type=P)
    parser.add_argument('--prior-manifest',type=P,help='defaults to prior.json beside the prior provenance')
    parser.add_argument('--prior-product')
    parser.add_argument('--gate',action='store_true')
    args=parser.parse_args(argv)
    prior=args.prior_manifest or args.prior_provenance.with_name('prior.json')
    dist=P('dist')
    prior_raw=prior.read_bytes()
    earlier=unique_json(prior_raw)
    now=unique_json((dist/'manifest.json').read_bytes())
    removed_paths,retirements=validate_release_transition(
        earlier,now,hashlib.sha256(prior_raw).hexdigest(),out=dist)
    diff=analyze(manifest_provenance(earlier,args.prior_provenance),
                 manifest_provenance(now,dist/'provenance.json'))
    if args.prior_product:
        import re,subprocess
        require(re.fullmatch('[a-f0-9]{40}',args.prior_product),'invalid prior product')
        def fetch(side,path):
            if side=='new':return (dist/path).read_bytes()
            return subprocess.check_output(['git','show',args.prior_product+':'+path])
        require(fetch('old','manifest.json')==prior_raw,'prior product mismatch')
        diff['clients']=client_delta(earlier,now,fetch)
        diff['clients']['priorProduct']=args.prior_product
    touched={row[0] for row in diff['added']+diff['removed']}
    old=earlier['services']
    new=now['services']
    if removed_paths:diff['retiredPaths']=sorted(removed_paths)
    if retirements:
        diff['declaredRetirements']=retirements
        diff['review'].append('declared published service retirement')
        touched.update(retirements)
        touched.update(v['replacement'] for v in retirements.values())
    unknown=set(diff.get('removedProvenanceOwners',[]))-retirements.keys()
    if unknown:diff['undeclaredProvenanceOwnerRetirements']=sorted(unknown)
    diff['membership']={k:dict(before=old.get(k,{}).get('members',[]),after=new.get(k,{}).get('members',[]))
        for k in sorted(set(old)|set(new)) if old.get(k,{}).get('members')!=new.get(k,{}).get('members')}
    if diff['membership']:diff['review'].append('membership change')
    touched.update(diff['membership'])
    bulk_changed={k:dict(before=old.get(k,{}).get('bulk'),after=new.get(k,{}).get('bulk')) for k in set(old)|set(new) if old.get(k,{}).get('bulk')!=new.get(k,{}).get('bulk')}
    if bulk_changed:
        diff['bulkChanges']=bulk_changed
        regional={k for k,v in bulk_changed.items() if any(x and x.get('scope')=='regional-fallback' for x in v.values())}
        if regional:diff['review'].append('optional regional fallback change')
        if set(bulk_changed)-regional:diff['review'].append('optional bulk filter change')
        touched.update(bulk_changed)
    order=relative_order(old,new)
    diff['orderAudit']=order
    changed_order=order['relativeOrderChanged']
    if changed_order:
        diff['order']=changed_order
        diff['review'].append('relative priority change')
        touched.update(changed_order)
    touched.update(k for k,d in now['services'].items() if touched.intersection(d.get('members',[])))
    diff['affected']=sorted(touched)
    diff['risk']='high' if diff['review'] else 'medium' if touched else 'low'
    print('Risk',diff['risk'],'affected entries',len(touched))
    P('.audit').mkdir(exist_ok=True)
    P('.audit/rule-diff.json').write_text(json.dumps(diff,indent=2)+'\n')
    print('Added',len(diff['added']),'removed',len(diff['removed']),'review',diff['review'])
    if diff['review'] and args.gate:
        source=os.getenv('GITHUB_SHA','')
        if (not source or os.getenv('REVIEWED_SOURCE')!=source or now.get('source')!=source
                or unknown):
            raise SystemExit('Review scope and supply the approved source SHA. Undeclared retirement requires a separate owner decision.')
if __name__=='__main__':
    main()
