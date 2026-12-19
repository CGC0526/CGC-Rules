"""Only explicitly reviewed redundant -domains aliases may retire; protect everything else."""
import json,re
from pathlib import Path as P
REGISTRY='profiles/retired-short-paths.json'
SHAPE=re.compile(r'^(Surge|Loon|Stash|Shadowrocket|mihomo)/(combined|non-ip|domain|classical)/([a-z0-9-]+)-domains\.(list|yaml)$')
HEX=re.compile(r'[a-f0-9]{64}\Z')
def require(test,why):
    if not test:raise ValueError(why)
def shape(path,r):
    m=SHAPE.fullmatch(path)
    require(m and set(r)=={'replacement','canonical','sha256'} and HEX.fullmatch(r['sha256']),(path,'invalid retirement shape'))
    c,f,stem,ext=m.groups()
    expect=f'{c}/short/{f}/{stem}.{ext}'
    source=re.fullmatch(r'[A-Za-z0-9._/-]+',r['canonical'])
    require(r['replacement']==expect and source and '..' not in r['canonical'] and r['canonical'].startswith(f'{c}/{f}/') and r['canonical']!=path and r['canonical'].endswith('.'+ext),(path,'replacement changes client or format'))
def load():
    path=P(REGISTRY)
    if not path.exists():return {}
    r=json.loads(path.read_text())
    require(set(r)=={'schema','scope','priorManifestSha256','priorFixed','paths'} and r['schema']==1 and r['scope']=='legacy-domains-aliases-only' and HEX.fullmatch(r['priorManifestSha256']) and re.fullmatch(r'[a-f0-9]{40}',r['priorFixed']) and isinstance(r['paths'],dict),'invalid retirement registry')
    require(r['paths'],'empty retirement registry')
    for p,row in r['paths'].items():shape(p,row)
    return r
def verify_targets(reg,files,pref):
    for old,r in reg.get('paths',{}).items():
        shape(old,r)
        new=r['replacement'];c=r['canonical']
        v=files.get(new,{});base=files.get(c,{})
        require(old not in files and pref.get(c)==new and v.get('aliasOf')==c and bool(base.get('client')) and v.get('sha256')==base.get('sha256') and v.get('bytes')==base.get('bytes'),(old,'retirement target not the same current payload'))
def verify_transition(old,new,old_manifest_digest=None):
    """The prior product, not the new code alone, authorizes the exact alias relationship."""
    prior=old.get('retiredPaths',{})
    now=new.get('retiredPaths',{})
    require(all(now.get(k)==v for k,v in prior.items()),'lost or changed an existing retirement record')
    removed=set(old['files'])-set(new['files'])
    newly=now.keys()-prior.keys()
    require(removed==newly,('unapproved path disappearance or retirement was not applied',sorted(removed^newly)[:10]))
    verify_targets({'paths':now},new['files'],new['shortPaths'])
    if newly:
        require(HEX.fullmatch(new.get('retirementBaseline','')) is not None,'retirement lacks prior manifest digest')
        if old_manifest_digest is not None:
            require(new['retirementBaseline']==old_manifest_digest,'retirement prior product changed')
    for p in newly:
        r=now[p];o=old['files'][p];n=old['files'].get(r['replacement'],{})
        require(not o.get('client') and o.get('aliasOf')==n.get('aliasOf')==r['canonical'] and old['shortPaths'].get(r['canonical'])==r['replacement'] and o['sha256']==n.get('sha256')==r['sha256'] and new['files'][r['replacement']]['sha256']==r['sha256'] and old['files'][p]['bytes']==new['files'][r['replacement']]['bytes'],(p,'prior alias and new target differ'))
    return removed
