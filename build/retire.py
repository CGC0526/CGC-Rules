"""Retire only reviewed legacy aliases or the two declared regional supplements."""
import gzip,hashlib,json,re
from pathlib import Path as P
REGISTRY='profiles/retired-short-paths.json'
REGIONAL_REGISTRY='profiles/retired-regional-paths.json'
WITNESS=P('profiles/regional-retirement-coverage')
REGIONAL_FIXED='263397c128919b31b0d63ec27f3d2bb33d96d79d'
REGIONAL_PRIOR='a3d6ab27cdc882068fff2c94e83d7a4dda184a2bcc69bfdd85a8ae85abd6dd32'
REGIONAL_IDS={'mainland-fallback':'mainland-regional','overseas-fallback':'overseas-regional'}
REGIONAL_LAYOUT={
    'Loon/combined/{}.list':('Loon','combined'),
    'Shadowrocket/combined/{}.list':('Shadowrocket','combined'),
    'Stash/classical/{}.yaml':('Stash','classical'),
    'Stash/domain/{}.yaml':('Stash','domain'),
    'Surge/combined/{}.list':('Surge','combined'),
    'Surge/domain/{}.list':('Surge','domain'),
    'Surge/non-ip/{}.list':('Surge','non-ip'),
    'mihomo/classical/{}.yaml':('mihomo','classical'),
    'mihomo/domain/{}.yaml':('mihomo','domain'),
    'sources/region-fallback/{}.list':(None,None),
    'sources/region-fallback/{}.tsv':(None,None),
}
REGIONAL_PATHS={layout.format(k):(k,new,layout.format(new),client,fmt)
                for k,new in REGIONAL_IDS.items() for layout,(client,fmt) in REGIONAL_LAYOUT.items()}
SHAPE=re.compile(r'^(Surge|Loon|Stash|Shadowrocket|mihomo)/(combined|non-ip|domain|classical)/([a-z0-9-]+)-domains\.(list|yaml)$')
HEX=re.compile(r'[a-f0-9]{64}\Z')
def require(test,why):
    if not test:raise ValueError(why)
def unique_json(raw):
    def reject_duplicate(pairs):
        result={}
        for k,v in pairs:
            require(k not in result,('duplicate JSON member',k))
            result[k]=v
        return result
    return json.loads(raw,object_pairs_hook=reject_duplicate)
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
    r=unique_json(path.read_bytes())
    require(set(r)=={'schema','scope','priorManifestSha256','priorFixed','paths'} and r['schema']==1 and r['scope']=='legacy-domains-aliases-only' and HEX.fullmatch(r['priorManifestSha256']) and re.fullmatch(r'[a-f0-9]{40}',r['priorFixed']) and isinstance(r['paths'],dict),'invalid retirement registry')
    require(r['paths'],'empty retirement registry')
    for p,row in r['paths'].items():shape(p,row)
    return r
def load_regional():
    path=P(REGIONAL_REGISTRY)
    if not path.exists():return {}
    r=unique_json(path.read_bytes())
    require(set(r)=={'schema','scope','priorManifestSha256','priorFixed','paths'} and r['schema']==1
            and r['scope']=='regional-supplements-only' and r['priorFixed']==REGIONAL_FIXED
            and r['priorManifestSha256']==REGIONAL_PRIOR and isinstance(r['paths'],dict)
            and r['paths'].keys()==REGIONAL_PATHS.keys(),'invalid regional retirement registry')
    for p,row in r['paths'].items():regional_shape(p,row)
    return r
def regional_shape(p,r):
    require(p in REGIONAL_PATHS,(p,'unexpected regional retirement path'))
    k,new,dest,client,fmt=REGIONAL_PATHS[p]
    require(set(r)=={'kind','oldId','replacementId','replacement','canonical','sha256'}
            and r['kind']=='regional-supplement' and r['oldId']==k and r['replacementId']==new
            and r['replacement']==r['canonical']==dest and HEX.fullmatch(r['sha256']),(p,'invalid regional retirement mapping'))
    return k,new,dest,client,fmt
def selector_rows(path,raw,client,fmt):
    from build.compile import host
    lines=raw.decode('utf-8').splitlines()
    if path.endswith('.yaml'):
        require(lines and lines[0]=='payload:',(path,'invalid YAML payload'))
        lines=[json.loads(l[4:]) if l.startswith('  - ') else None for l in lines[1:]]
    rows=set()
    for row in lines:
        require(isinstance(row,str),(path,'invalid selector'))
        if path.endswith('.tsv'):
            t,v,_=row.split('\t')
            require(t in ('full','domain'),(path,'invalid source selector'))
            t='DOMAIN-SUFFIX' if t=='domain' else 'DOMAIN'
        elif fmt=='domain':
            prefix='.' if client=='Surge' else '+.'
            t,v=('DOMAIN-SUFFIX',row[len(prefix):]) if row.startswith(prefix) else ('DOMAIN',row)
        else:
            t,v=row.split(',')
            require(t in ('DOMAIN','DOMAIN-SUFFIX'),(path,'invalid regional selector'))
        require(host(v)==v,(path,'invalid selector hostname'))
        rows.add((t,v))
    require(rows and len(rows)==len(lines),(path,'empty or duplicate regional selectors'))
    return rows
def verify_regional_coverage(reg,files,out):
    """Use frozen baseline membership as an offline test witness, never as an active list."""
    if not reg:return
    evidence={}
    for k in REGIONAL_IDS:
        path=f'sources/region-fallback/{k}.list'
        raw=gzip.decompress((WITNESS/f'{k}.coverage-witness.gz').read_bytes())
        require(hashlib.sha256(raw).hexdigest()==reg['paths'][path]['sha256'],(path,'baseline witness bytes changed'))
        evidence[k]=selector_rows(path,raw,None,None)
    for p,r in reg['paths'].items():
        k,new,dest,client,fmt=regional_shape(p,r)
        dest_raw=(out/dest).read_bytes()
        require(hashlib.sha256(dest_raw).hexdigest()==files[dest]['sha256'],(dest,'replacement bytes changed'))
        proposed=selector_rows(dest,dest_raw,client,fmt)
        suf={v for t,v in proposed if t=='DOMAIN-SUFFIX'}
        for t,v in evidence[k]:
            parts=v.split('.')
            require((t,v) in proposed or any('.'.join(parts[i:]) in suf for i in range(len(parts))),
                    (p,(t,v),'replacement loses a baseline match'))
def verify_targets(reg,files,pref):
    paths=reg.get('paths',{})
    targets=set()
    regional=set()
    for old,r in paths.items():
        dest=r.get('replacement')
        require(isinstance(dest,str) and dest not in paths and dest not in targets,
                (old,'missing, chained, cyclic or repeated retirement replacement'))
        targets.add(dest)
        if r.get('kind')=='regional-supplement':
            k,new,dest,client,fmt=regional_shape(old,r)
            target=files.get(dest,{})
            require(old not in files and target and
                    (target.get('id'),target.get('client'),target.get('format'),target.get('aliasOf'))==
                    (new if client else None,client,fmt,None),(old,'regional replacement client, format or ID mismatch'))
            regional.add(old)
            continue
        shape(old,r)
        new=r['replacement'];c=r['canonical']
        v=files.get(new,{});base=files.get(c,{})
        require(old not in files and pref.get(c)==new and v.get('aliasOf')==c and bool(base.get('client')) and v.get('sha256')==base.get('sha256') and v.get('bytes')==base.get('bytes'),(old,'retirement target not the same current payload'))
    require(not regional or regional==REGIONAL_PATHS.keys(),'partial regional retirement declaration')
    require(not regional or not any(d.get('id') in REGIONAL_IDS for d in files.values()),'retired regional client artifact remains')
def verify_transition(old,new,old_manifest_digest=None):
    """The signed prior-product digest authorizes the exact path and ID transition."""
    prior=old.get('retiredPaths',{})
    now=new.get('retiredPaths',{})
    require(all(now.get(k)==v for k,v in prior.items()),'lost or changed an existing retirement record')
    removed=set(old['files'])-set(new['files'])
    newly=now.keys()-prior.keys()
    require(removed==newly,('unapproved path disappearance or retirement was not applied',sorted(removed^newly)[:10]))
    verify_targets({'paths':now},new['files'],new['shortPaths'])
    new_regions={p for p in newly if now[p].get('kind')=='regional-supplement'}
    regions={p for p in now if now[p].get('kind')=='regional-supplement'}
    require(not regions or new.get('regionalRetirementBaseline')==REGIONAL_PRIOR,'regional retirement baseline changed')
    require(not regions or not new['services'].keys() & REGIONAL_IDS.keys(),'retired regional ID remains live')
    if new_regions:
        require(new_regions==REGIONAL_PATHS.keys() and old_manifest_digest==REGIONAL_PRIOR,
                'regional retirement requires the exact reviewed prior product')
        for old_id,new_id in REGIONAL_IDS.items():
            for i,branch,variant in ((old_id,old,'remainder'),(new_id,old,'standalone'),(new_id,new,'standalone')):
                b=branch['services'].get(i,{}).get('bulk',{})
                require(b.get('scope')=='regional-fallback' and b.get('variant')==variant,(i,'regional scope or variant changed'))
        for p in new_regions:
            r=now[p];k,new_id,dest,client,fmt=regional_shape(p,r);o=old['files'][p];n=old['files'].get(dest,{})
            require(n and o['sha256']==r['sha256'] and
                    (o.get('id'),o.get('client'),o.get('format'),o.get('aliasOf'))==(k if client else None,client,fmt,None) and
                    (n.get('id'),n.get('client'),n.get('format'),n.get('aliasOf'))==(new_id if client else None,client,fmt,None),
                    (p,'reviewed prior path identity changed'))
    alias_new=newly-new_regions
    if alias_new:
        require(HEX.fullmatch(new.get('retirementBaseline','')) is not None,'retirement lacks prior manifest digest')
        if old_manifest_digest is not None:
            require(new['retirementBaseline']==old_manifest_digest,'retirement prior product changed')
    for p in alias_new:
        r=now[p];o=old['files'][p];n=old['files'].get(r['replacement'],{})
        require(not o.get('client') and o.get('aliasOf')==n.get('aliasOf')==r['canonical'] and old['shortPaths'].get(r['canonical'])==r['replacement'] and o['sha256']==n.get('sha256')==r['sha256'] and new['files'][r['replacement']]['sha256']==r['sha256'] and old['files'][p]['bytes']==new['files'][r['replacement']]['bytes'],(p,'prior alias and new target differ'))
    return removed

def validate_release_transition(old,new,prior_digest,*,out=None):
    """Shared report/continuity policy: derive ID retirement from proven path records."""
    removed=verify_transition(old,new,prior_digest)
    paths=new.get('retiredPaths',{})
    declared={p:r for p,r in paths.items() if r.get('kind')=='regional-supplement'}
    retirements={}
    for p in sorted(removed):
        r=declared.get(p)
        if r:
            entry=retirements.setdefault(r['oldId'],dict(replacement=r['replacementId'],paths=[]))
            require(entry['replacement']==r['replacementId'],(p,'inconsistent service replacement'))
            entry['paths'].append(p)
    require(old['services'].keys()-new['services'].keys()==retirements.keys(),
            'lost or misdeclared published ID')
    for p in old['files'].keys()-removed:
        require(all(old['files'][p].get(a)==new['files'][p].get(a) for a in ('id','format','client','aliasOf')),
                (p,'published path identity changed'))
    if declared and out is not None:
        registry=load_regional()
        require(registry and registry['paths']==declared,'regional transition differs from exact source declaration')
        verify_regional_coverage(registry,new['files'],out)
    return removed,retirements
