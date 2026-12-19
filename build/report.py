"""Summarize candidate risk without using a raw rule count as an approval."""
import sys,json
from pathlib import Path as P
def read(p):return json.loads(P(p).read_text())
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
    if set(k for k,_,_ in before)-set(k for k,_,_ in after):changes['review'].append('retired service')
    return changes
if __name__=='__main__':
    diff=analyze(read(sys.argv[1]),read('dist/provenance.json'))
    now=read('dist/manifest.json')
    touched={row[0] for row in diff['added']+diff['removed']}
    prior=P(sys.argv[1]).with_name('prior.json')
    if prior.exists():
        old=read(prior)['services']
        new=now['services']
        diff['membership']={k:dict(before=old.get(k,{}).get('members',[]),after=new.get(k,{}).get('members',[]))
            for k in sorted(set(old)|set(new)) if old.get(k,{}).get('members')!=new.get(k,{}).get('members')}
        if diff['membership']:diff['review'].append('membership change')
        if any(k not in new for k in old):raise SystemExit('lost published ID')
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
    if diff['review'] and '--gate' in sys.argv:
        import os
        if os.getenv('REVIEWED_SOURCE')!=os.getenv('GITHUB_SHA','not-approved') or 'retired service' in diff['review']:
            raise SystemExit('Review scope and supply the approved source SHA. Retirement requires a separate owner decision.')
