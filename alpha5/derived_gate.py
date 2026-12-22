"""Compare actual baseline/pilot regional products without mistaking partial for full."""
import json,sys
from collections import Counter
from pathlib import Path
from build.coverage_map import CLIENTS,report

LIMITS={'mainland-regional':('mainland-plus',4),'overseas-regional':('global-plus',118)}
RANK={'absent':0,'partial':1,'covered':2}

def compare_reports(before,after,limit):
    if before['inputs'][0]!=after['inputs'][0]:
        raise ValueError('curated target changed: not an isolated derived comparison')
    b={tuple(r[0]):r[1] for r in before['rows']}
    a={tuple(r[0]):r[1] for r in after['rows']}
    if b.keys()!=a.keys() or len(b)!=before['targetRows'] or len(a)!=after['targetRows']:
        raise ValueError('target selector inventory changed')
    transitions=[];counts=Counter()
    for row in sorted(b):
        x,y=b[row],a[row]
        if RANK[y]<RANK[x]:
            raise ValueError(('coverage regression',row,x,y))
        if row[0]=='DOMAIN-SUFFIX' and x!='covered' and y=='covered':
            raise ValueError(('impossible suffix completion by exact-only addition',row,x,y))
        counts[x+'->'+y]+=1
        if x!=y:transitions.append(dict(selector=list(row),before=x,after=y))
    if after['absent']>limit:raise ValueError(('original threshold failed',after['absent'],limit))
    return dict(limit=limit,before={k:before[k] for k in ('targetRows','covered','partial','absent')},
                after={k:after[k] for k in ('targetRows','covered','partial','absent')},
                transitions=dict(counts),changedSelectors=transitions,
                completeCoverageGain=after['covered']-before['covered'],
                partialCoverageGain=after['partial']-before['partial'],
                beforeInputHash=before['inputHash'],afterInputHash=after['inputHash'])

def run(before,after):
    result=[]
    for c in CLIENTS:
        for region,(target,limit) in LIMITS.items():
            b=report(before,target,[region],True,c);a=report(after,target,[region],True,c)
            result.append(dict(client=c,region=region,target=target,**compare_reports(b,a,limit)))
    return result

if __name__=='__main__':
    if len(sys.argv)!=3:raise SystemExit('usage: python -m alpha5.derived_gate BASELINE_DIST PILOT_DIST')
    print(json.dumps(run(Path(sys.argv[1]),Path(sys.argv[2])),ensure_ascii=False,indent=2))
