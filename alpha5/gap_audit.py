"""Inventory every existing unclassified target selector with provenance, not a routing decision."""
import csv,json,sys
from collections import Counter,defaultdict
from pathlib import Path
from build.coverage_map import CLIENTS,report
from build.region_fallback import SHARED
from .baseline import replay,check,PIN

def shared(row):
    t,h=row
    return sorted(s for s in SHARED if h==s or h.endswith('.'+s) or t=='DOMAIN-SUFFIX' and s.endswith('.'+h))

def run(root,out):
    m=replay(root)[0]
    prov=defaultdict(set)
    for p in json.loads((root/'provenance.json').read_bytes()):
        prov[p['type'],p['value']].add(p['owner'])
    common=None
    for c in CLIENTS:
        a=report(root,'global-plus',['overseas-regional'],True,c)
        cn=report(root,'global-plus',['mainland-regional'],True,c)
        other={tuple(r[0]):r[1] for r in cn['rows']}
        records=[dict(type=row[0],host=row[1],mainland=other[tuple(row)],overseas=status,
                      owners=sorted(prov[tuple(row)]),cnLabel=row[1].endswith('.cn'),sharedRoots=shared(row),
                      decision='manual-review')
                 for row,status,_,_ in a['rows'] if status=='absent']
        check(len(records)==a['absent']==108 and all(r['owners'] for r in records),c)
        if common is None:common=records
        else:check(common==records,'five client gaps differ')
    counts=Counter('shared' if x['sharedRoots'] else 'cn-label' if x['cnLabel'] else 'other' for x in common)
    types=Counter(r['type'] for r in common)
    coverage=Counter(r['mainland'] for r in common)
    out.mkdir(parents=True)
    (out/'gap-audit.json').write_text(json.dumps(dict(manifest=PIN,scope='Fixed global-plus relative to both standalone regions; domain-only',
        counts=counts,types=types,mainland=coverage,records=common,publish=False),indent=2,ensure_ascii=False)+'\n')
    with (out/'gap-roster.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(['类型','匹配值','正式服务ID','大陆可比','海外可比','中国域名后缀','共享根风险','复核'])
        for r in common:w.writerow([r['type'],r['host'],'|'.join(r['owners']),r['mainland'],r['overseas'],
                             r['cnLabel'],'|'.join(r['sharedRoots']),'独立证据待审'])
    print('gap',counts,types,coverage)
if __name__=='__main__':run(*map(Path,sys.argv[1:]))
