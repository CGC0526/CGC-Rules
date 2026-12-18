"""Summarize candidate risk without using a raw rule count as an approval."""
import sys,json
from pathlib import Path as P
def read(p):return json.loads(P(p).read_text())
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
    P('.audit').mkdir(exist_ok=True)
    P('.audit/rule-diff.json').write_text(json.dumps(diff,indent=2)+'\n')
    print('Added',len(diff['added']),'removed',len(diff['removed']),'review',diff['review'])
    if diff['review'] and '--gate' in sys.argv:
        import os
        if os.getenv('REVIEWED_SOURCE')!=os.getenv('GITHUB_SHA','not-approved') or 'retired service' in diff['review']:
            raise SystemExit('Review scope and supply the approved source SHA. Retirement requires a separate owner decision.')
