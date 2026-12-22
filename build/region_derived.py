"""Evidence-backed exact regional derivation from an existing core suffix.

This pilot registry is independent of the B7R direct-exact registry. Validation
checks structure and current selector semantics, not the truth of web evidence.
Only separately reviewed dev entries may be registered; no core mutation.
"""
import datetime,json,re
from collections import defaultdict
from pathlib import Path
from urllib.parse import urlsplit

REGISTRY=Path('overrides/region-derived-exact.json')
PILOT_LIMIT=5
KEYS={'type','host','owner','ownerSuffix','region','evidenceId','priorEvidenceId',
      'reviewed','hostProof','regionProof','ownership','boundary','scope','status'}
PROOF_KEYS={'url','locator','fact'}
# Conservative pilot exclusions; specialist policy overlap isn't deleted or overridden.
BLOCKED_OWNERS={'lan','auth','shared-google','aws','azure','cloudflare','cloudflare-cn',
                'pcdn','httpdns','dns-bogus-ip','basic','enhanced','privacy','ads',
                'ad-extended','tracking','cdn77','pagecdn','bootcdn','game-download-cn',
                'game-download-delivery-cn','game-download-global-selected'}

def parse_registry(raw):
    from build.compile import need
    def unique(pairs):
        obj={}
        for k,v in pairs:
            need(k not in obj,('duplicate derived JSON key',k))
            obj[k]=v
        return obj
    payload=json.loads(raw,object_pairs_hook=unique)
    need(isinstance(payload,dict) and set(payload)=={'schema','mode','entries'}
         and type(payload['schema']) is int and payload['schema']==1 and payload['mode']=='pilot'
         and isinstance(payload['entries'],list),'derived registry schema')
    need(len(payload['entries'])<=PILOT_LIMIT,'derived pilot limit')
    return payload['entries']

def read_registry():
    from build.compile import need
    need(REGISTRY.is_file(),'missing derived registry')
    raw=REGISTRY.read_text(encoding='utf-8')
    return raw,parse_registry(raw)

def evidence_urls(proofs):
    from build.compile import need,host
    need(isinstance(proofs,list) and 1<=len(proofs)<=8,'derived proof inventory')
    urls=set()
    for p in proofs:
        need(isinstance(p,dict) and set(p)==PROOF_KEYS,'derived proof schema')
        need(all(isinstance(p[k],str) and p[k].strip() for k in PROOF_KEYS),'empty derived proof')
        u=p['url']
        need(not any(ch.isspace() for ch in u) and '\\' not in u,'unsafe derived proof URL')
        parsed=urlsplit(u)
        need(parsed.scheme=='https' and parsed.hostname and '.' in parsed.hostname
             and not parsed.username and not parsed.password and not parsed.fragment
             and parsed.port in (None,443) and host(parsed.hostname)==parsed.hostname,
             'unsafe derived proof URL')
        need(u not in urls,'duplicate derived proof URL')
        urls.add(u)
    return urls

def validate(core,sets,entries,direct_entries=()):
    from build.compile import need,host
    from build.region_fallback import SHARED,tails,CLASSES
    from build.coverage_map import Index
    need(set(sets)==set(CLASSES),'derived region inventory')
    need(isinstance(entries,list) and len(entries)<=PILOT_LIMIT,'derived pilot limit')
    additions={k:[] for k in sets}
    if not entries:return additions
    indexes={}
    for region,(_,_,rows) in sets.items():
        idx=Index();idx.add(0,region,rows);indexes[region]=idx
    exact=defaultdict(set);suffix=defaultdict(set)
    for owner,rows in core.items():
        for t,v in rows:
            if t=='DOMAIN':exact[v].add(owner)
            elif t=='DOMAIN-SUFFIX':suffix[v].add(owner)
    seen={x['host'] for x in direct_entries}
    ids={x['evidenceId'] for x in direct_entries}
    prior=set()
    for item in entries:
        need(isinstance(item,dict) and set(item)==KEYS,'derived entry schema')
        h,k,anchor,r,eid,pre=(item[x] for x in ('host','owner','ownerSuffix','region','evidenceId','priorEvidenceId'))
        need(all(isinstance(x,str) and x for x in (h,k,anchor,r,eid,pre)), 'derived identity')
        need(item['type']=='DOMAIN' and item['scope']=='derived-exact-regional'
             and item['status']=='reviewed-dev' and item['ownership']=='dedicated-service','derived exact admission')
        need('.' in h and host(h)==h and h not in seen,'derived duplicate or invalid exact')
        need('.' in anchor and host(anchor)==anchor and anchor in tails(h),'derived suffix boundary')
        need(k in core and k not in BLOCKED_OWNERS
             and not k.startswith(('ads-','tracking-','compat-','shared-','reject-','dns-','game-download-')),
             ('derived owner excluded',k))
        need(not exact.get(h),('explicit DOMAIN already exists; use direct review path',h))
        covers=[a for a in tails(h) if k in suffix.get(a,set())]
        need(bool(covers) and covers[0]==anchor,('derived owner suffix missing or not closest',h,k,anchor))
        owners=set().union(*(suffix.get(a,set()) for a in tails(h)))
        need(owners=={k},('ambiguous independent owners',h,sorted(owners)))
        need(r in sets and all(idx.classify(('DOMAIN',h))[0]=='absent' for idx in indexes.values()),
             ('existing or opposite regional match',h))
        need(not set(tails(h)) & set(SHARED),('derived shared namespace',h))
        need(re.fullmatch(r'A4-[A-Z0-9][A-Z0-9-]{2,75}',eid) and eid not in ids,
             ('derived evidence ID',eid))
        need(re.fullmatch(r'B7R02-(?:P|LEAD)-E[0-9]{3}',pre) and pre not in prior,('prior evidence ID',pre))
        need(isinstance(item['reviewed'],str) and datetime.date.fromisoformat(item['reviewed']).isoformat()==item['reviewed'],'derived review date')
        need(isinstance(item['boundary'],str) and item['boundary'].strip(),'derived evidence boundary')
        host_urls=evidence_urls(item['hostProof']);region_urls=evidence_urls(item['regionProof'])
        need(host_urls.isdisjoint(region_urls),'host and regional proof must be distinct references')
        ids.add(eid);seen.add(h);prior.add(pre);additions[r].append(('DOMAIN',h))
    return {k:sorted(v) for k,v in additions.items()}
