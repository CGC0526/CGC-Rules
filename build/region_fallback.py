"""Two standalone domain-only regions, with independently pinned source data."""
import json,re,unicodedata
from pathlib import Path as P
ROOT=P('sources/region-fallback')
LOCK=ROOT/'lock.json'
CLASSES={
    'mainland-regional':('大陆兜底规则','GEOLOCATION-CN'),
    'overseas-regional':('海外兜底规则','GEOLOCATION-!CN'),
}
DNS_PATH=ROOT/'mainland-dnsmasq.tsv'
DNS_LICENSE=P('sources/LICENSE.dnsmasq-china-list')
DNS_RAW='https://raw.githubusercontent.com/felixonmars/dnsmasq-china-list/'
PIN_REGISTRY='https://github.com/v2fly/domain-list-community/releases/download/'
SHARED=(
 'amazonaws.com amazonaws.com.cn awsstatic.com azurestaticapps.net azureedge.net azurefd.net azurewebsites.net blob.core.windows.net windows.net cloudapp.net '
 'cloudfront.net cloudflare.net cloudflare.com workers.dev pages.dev vercel.app web.app firebaseapp.com appspot.com gstatic.com googleusercontent.com '
 'googleapis.com github.io netlify.app fastly.net fastlylb.net akamai.net akamaized.net akamaihd.net edgesuite.net edgekey.net onetrust.com omtrdc.net '
 'aliyuncs.com qcloud.com myqcloud.com cloud.tencent.com cdn77.org llnw.net llnwi.net edgecastcdn.net bwcdn.net'
).split()
def tails(v):
    labels=v.split('.')
    return ['.'.join(labels[i:]) for i in range(len(labels))]
def intersects(a,b):
    full={v for t,v in b}
    suf={v for t,v in b if t=='DOMAIN-SUFFIX'}
    ancestors={p for v in full for p in tails(v)[1:]}
    return {(t,v) for t,v in a if v in full or any(p in suf for p in tails(v)[1:]) or t=='DOMAIN-SUFFIX' and v in ancestors}
def load(core, existing=()):
    from build.compile import host,digest,need
    r=json.loads(LOCK.read_text())
    need(r['schema']==2 and r['license']=='MIT' and r['policy']=='standalone-regions-v2','region lock')
    need(re.fullmatch('[a-f0-9]{40}',r['sourceCommit']),'region source lock')
    need(re.fullmatch('[0-9]{14}',r['releaseTag']) and all(re.fullmatch('[a-f0-9]{64}',r[k]) for k in ('exportSha256','pslSha256','licenseSha256')),'region source metadata')
    need(digest(P('sources/LICENSE.v2fly').read_bytes())==r['licenseSha256'],'region license')
    need(r['sets'].keys()==CLASSES.keys(),'region set inventory')
    sets={}
    for k,(title,label) in CLASSES.items():
        rec=r['sets'][k]
        need(rec['category']==label,'region category')
        path=ROOT/(k+'.tsv')
        raw=path.read_bytes()
        need(0<len(raw)<2_000_000 and digest(raw)==rec['sha256'],'region snapshot digest')
        rows=[]
        for l in raw.decode('ascii').splitlines():
            t,v,src=l.split('\t')
            need(t in ('full','domain') and '.' in v and host(v)==v and re.fullmatch(r'[a-z0-9!_\-]+(?:,[a-z0-9!_\-]+)*',src),('regional row',l))
            rows.append(('DOMAIN' if t=='full' else 'DOMAIN-SUFFIX',v))
        need(len(rows)==len(set(rows))==rec['rows'] and rows,'region list inventory')
        if k=='mainland-regional':
            d=r['dnsmasq']
            need(set(d)=={'commit','license','licenseSha256','sourceSha256','selectedSha256','rows'}
                 and re.fullmatch(r'[a-f0-9]{40}',d['commit']) and d['license']=='WTFPL-2.0'
                 and all(re.fullmatch(r'[a-f0-9]{64}',d[x]) for x in ('licenseSha256','sourceSha256','selectedSha256')),
                 'dnsmasq source lock')
            need(digest(DNS_LICENSE.read_bytes())==d['licenseSha256'],'dnsmasq license')
            sel=DNS_PATH.read_bytes()
            need(0<len(sel)<8_000_000 and digest(sel)==d['selectedSha256'],'dnsmasq snapshot digest')
            domain=sel.decode('ascii').splitlines()
            additions=[('DOMAIN-SUFFIX',v) for v in domain]
            need(domain==sorted(set(domain)) and len(domain)==d['rows'] and
                 all('.' in v and host(v)==v for v in domain),'dnsmasq selected domains')
            need(not intersects(additions,rows),'dnsmasq crosses prior match or expands an existing selector')
            rows.extend(additions)
        need(not intersects(rows,{('DOMAIN-SUFFIX',v) for v in SHARED}),('independent regional contains shared namespace',k))
        suffix={v for t,v in rows if t=='DOMAIN-SUFFIX'}
        need(not any(any(x in suffix for x in tails(v)[t=='DOMAIN-SUFFIX':]) for t,v in rows),'redundant regional row')
        sets[k]=(path,raw,rows)
    need(not intersects(sets['mainland-regional'][2],sets['overseas-regional'][2]),'cross-region intersection')
    # Independent, exact-only region supplements do not alter either upstream snapshot.
    from build.region_supplements import read_registry,validate
    _,entries=read_registry()
    if entries:
        additions=validate(core,sets,entries)
        for k,(path,raw,rows) in sets.items():
            rows.extend(additions[k])
        need(not intersects(sets['mainland-regional'][2],sets['overseas-regional'][2]),'supplement crosses regions')
    # Alpha 4: separate evidence-backed exact derivation, after unchanged direct admission.
    from build.region_derived import read_registry as read_derived,validate as validate_derived
    _,derived=read_derived()
    if derived:
        additions=validate_derived(core,sets,derived,entries)
        for k,(path,raw,rows) in sets.items():
            rows.extend(additions[k])
        need(not intersects(sets['mainland-regional'][2],sets['overseas-regional'][2]),'derived crosses regions')
    # R3: closed, explicit service admission, independent of pinned regional selection.
    from build.region_r3 import read_registry as read_r3,validate as validate_r3
    _,r3_entries=read_r3()
    sets['mainland-regional'][2].extend(validate_r3(core,sets,r3_entries))
    need(not intersects(sets['mainland-regional'][2],sets['overseas-regional'][2]),'R3 crosses regions')
    return r,sets
def add(info,write,index,core,formats,files,out):
    from build.compile import digest
    from build.region_supplements import REGISTRY,read_registry
    r,sets=load(core)
    registry,entries=read_registry()
    from build.region_derived import REGISTRY as DERIVED_REGISTRY,read_registry as read_derived
    derived_registry,derived_entries=read_derived()
    # Empty pilot registry is a strict no-op for the published product inventory.
    if derived_entries:
        write(str(DERIVED_REGISTRY),derived_registry)
    if registry is not None:
        write(str(REGISTRY),registry)
    from build.region_r3 import REGISTRY as R3_REGISTRY,read_registry as read_r3
    r3_registry,r3_entries=read_r3()
    write(str(R3_REGISTRY),r3_registry)
    write('overrides/r3-coverage.json',P('overrides/r3-coverage.json').read_text())
    cat=index['ai/catalog.json'];primary={'id':'regional-fallback','label':'地区规则与兜底'}
    cat['categories'][primary['id']]=primary['label']
    write(str(LOCK),LOCK.read_text())
    write(str(DNS_PATH),DNS_PATH.read_text())
    write(str(DNS_LICENSE),DNS_LICENSE.read_text())
    for k,(p,raw,rows) in sets.items():
        title,label=CLASSES[k]; path=str(ROOT/(k+'.list'))
        reasons=['optional-special','policy-sensitive','region-boundary']
        cl=dict(primary=primary,categories=[primary],reviewReasons=reasons,role='可独立订阅的地区域名',roleEvidence='explicit')
        plain=''.join(t+','+v+'\n' for t,v in rows)
        write(path,plain);write(str(p),raw.decode())
        src=PIN_REGISTRY+r['releaseTag']+'/dlc.dat_plain.yml'
        mainland=k=='mainland-regional'
        dns_src=DNS_RAW+r['dnsmasq']['commit']+'/accelerated-domains.china.conf'
        license='MIT AND WTFPL-2.0' if mainland else 'MIT'
        refs=[src,dns_src] if mainland else [src]
        bulk=dict(license=license,version=r['sourceCommit'],sourceUrl=src,sourceCategory=label,
            licensePath='sources/LICENSE.v2fly',matchesPath=path,rowProvenancePath=str(p),
            sha256=digest(plain.encode()),defaultEnabled=False,scope='regional-fallback',requiresReview=True,
            variant='standalone',exclusiveWith=[],precedence='after explicit policies, before final; never auto-assign policy',
            usage='use for broad coverage without assuming any private configuration; overlaps specialists intentionally')
        if mainland:
            bulk['additionalSources']=[dict(license=r['dnsmasq']['license'],licensePath=str(DNS_LICENSE),
                sourceUrl=dns_src,version=r['dnsmasq']['commit'],rowProvenancePath=str(DNS_PATH),
                sourceSha256=r['dnsmasq']['sourceSha256'],rows=r['dnsmasq']['rows'])]
        supplemental=[item for item in entries if item['region']==k]
        if supplemental:
            # Cite independently extracted public facts, not a redistributed upstream list.
            bulk.setdefault('additionalSources',[]).append(dict(
                license='MIT',licensePath='LICENSE',version=digest(registry.encode()),
                rowProvenancePath=str(REGISTRY),sourceSha256=digest(registry.encode()),
                rows=len(supplemental),sourceType='independent-exact-evidence'))
            bulk['regionalSupplement']=dict(path=str(REGISTRY),rows=len(supplemental),
                sha256=digest(registry.encode()),status='reviewed-dev',type='DOMAIN')
        derived=[item for item in derived_entries if item['region']==k]
        if derived:
            bulk.setdefault('additionalSources',[]).append(dict(
                license='MIT',licensePath='LICENSE',version=digest(derived_registry.encode()),
                rowProvenancePath=str(DERIVED_REGISTRY),sourceSha256=digest(derived_registry.encode()),
                rows=len(derived),sourceType='derived-exact-evidence'))
            bulk['regionalDerivedSupplement']=dict(path=str(DERIVED_REGISTRY),rows=len(derived),
                sha256=digest(derived_registry.encode()),status='reviewed-dev',type='DOMAIN',
                ownerSelectorType='DOMAIN-SUFFIX')
        if mainland:
            bulk.setdefault('additionalSources',[]).append(dict(
                license='MIT',licensePath='LICENSE',version=digest(r3_registry.encode()),
                rowProvenancePath=str(R3_REGISTRY),sourceSha256=digest(r3_registry.encode()),
                rows=len(r3_entries),sourceType='R3-dedicated-domestic-service-evidence'))
            bulk['regionalR3Supplement']=dict(path=str(R3_REGISTRY),rows=len(r3_entries),
                sha256=digest(r3_registry.encode()),status='reviewed-dev',type='DOMAIN-SUFFIX')
        aliases=[title, '国内地区' if mainland else '海外地区', 'Mainland Regional' if mainland else 'Overseas Regional']
        info[k]=dict(aliases=aliases,source='@regional-fallback',count=len(rows),bulk=bulk)
        forms={}
        for client,fmt,part,data in formats(rows):
            out=f'{client}/{fmt}/{k}.'+('yaml' if client in ('Stash','mihomo') else 'list')
            write(out,data,id=k,client=client,format=fmt,count=len(part),license=license)
            forms.setdefault(client,{})[fmt]=out
        rec={c:'domain' if c=='Surge' else 'classical' if c in ('Stash','mihomo') else 'combined' for c in forms}
        bucket=f'ai/details/{k[0]}.json'
        detail=dict(kind='special',aliases=aliases,count=len(rows),requiresReview=True,device='unverified',classification=cl,
            coverageBoundary=dict(shape='regional-fallback',business='unverified',device='unverified',depthReviewSuggested=False,evidence='snapshot'),
            recommended=rec,formats=forms,bulk=bulk,sourceReferences={'@regional-fallback':refs},scope='regional-fallback',matchesPath=path)
        if supplemental:
            detail['sourceReferences']['@regional-exact-additions']=sorted({u for item in supplemental for u in item['proof']})
            detail['coverageBoundary']['evidence']='snapshot+reviewed-exact'
        if derived:
            detail['sourceReferences']['@regional-derived-exact']=sorted({
                p['url'] for item in derived for kind in ('hostProof','regionProof') for p in item[kind]})
            detail['coverageBoundary']['evidence']+= '+reviewed-derived-exact'
        if mainland:
            detail['sourceReferences']['@regional-r3-reviewed']=sorted({u for item in r3_entries for u in item['proof']})
            detail['coverageBoundary']['evidence']+='+reviewed-r3-service'
        index.setdefault(bucket,dict(schema=1,releaseVersion=cat['releaseVersion'],ids={}))['ids'][k]=detail
        cat['ids'][k]=dict(kind='special',aliases=aliases,count=len(rows),detail=bucket,groups=[],requiresReview=True,primaryCategory=primary['id'],reviewReasons=reasons)
        for a in [k,*aliases]:
            a=unicodedata.normalize('NFKC',a).casefold().strip()
            cat['aliases'][a]=sorted(set(cat['aliases'].get(a,[]))|{k})
        cat['refResolution']['bulkMatches'][k]=path
