"""Opt-in regional remainders. No membership in the core ownership graph."""
import json,re,unicodedata
from pathlib import Path as P
ROOT=P('sources/region-fallback')
LOCK=ROOT/'lock.json'
CLASSES={
    'mainland-regional':('国内地区','GEOLOCATION-CN'),
    'overseas-regional':('海外地区','GEOLOCATION-!CN'),
    'mainland-fallback':('国内兜底补集','GEOLOCATION-CN'),
    'overseas-fallback':('海外兜底补集','GEOLOCATION-!CN'),
}
SAME_REGION=(('mainland-regional','mainland-fallback'),('overseas-regional','overseas-fallback'))
PIN_REGISTRY='https://github.com/v2fly/domain-list-community/releases/download/'
CHECK_HOSTS={
 'apple.com','accounts.google.com','account.apple.com','chatgpt.com','qlogo.cn','paypal.com','alipay.com','tencent.com','steamcontent.com','api.openai.com',
 'netflix.com','gs.apple.com','cloudflare.com','cloudfront.net','windows.net','t.me','github.com','telemetry.microsoft.com',
}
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
def review_overlap(key,rows,protected):
    overlap=intersects(rows,protected)
    if overlap:
        raise ValueError(f'{key}: specialist intersection requires manual review; preserve standalone coverage, record rationale before editing the derivative: {sorted(overlap)[:6]}')


def reviewed_pairs(existing,registry):
    """Keep every other owner and every other selector under the full gate."""
    pending={(r['owner'],r['type'],r['value']) for r in registry}
    if len(pending)!=len(registry) or any(not r['reason'] for r in registry):
        raise ValueError('duplicate or unexplained regional review')
    protected=set()
    for owner,t,v in existing:
        if (owner,t,v) in pending:
            pending.remove((owner,t,v))
        else:
            protected.add((t,v))
    if pending:
        raise ValueError('stale regional review: '+str(sorted(pending)))
    return protected


def load(core, existing=()):
    from build.compile import host,digest,need
    r=json.loads(LOCK.read_text())
    need(r['schema']==1 and r['license']=='MIT' and r['policy']=='optional-region-fallback-v1','region lock')
    need(re.fullmatch('[a-f0-9]{40}',r['sourceCommit']),'region source lock')
    need(re.fullmatch('[0-9]{14}',r['releaseTag']) and all(re.fullmatch('[a-f0-9]{64}',r[k]) for k in ('exportSha256','pslSha256','licenseSha256')),'region source metadata')
    need(digest(P('sources/LICENSE.v2fly').read_bytes())==r['licenseSha256'],'region license')
    need(r['sets'].keys()==CLASSES.keys(),'region set inventory')
    reviewed=json.loads(P('overrides/regional-overlaps.json').read_bytes())
    protected=({(t,v) for rows in core.values() for t,v in rows if t in ('DOMAIN','DOMAIN-SUFFIX')}
               |{('DOMAIN-SUFFIX',v) for v in SHARED}|{('DOMAIN',v) for v in CHECK_HOSTS}|reviewed_pairs(existing,reviewed))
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
        if k.endswith('-fallback'):
            # Only an identical selector in this derivative may be shared.
            allowed={(x['type'],x['value']) for x in reviewed if x['derivative']==k}
            shared={(x['type'],x['value']) for x in reviewed}
            need(allowed<=set(rows) and intersects(rows,shared)==allowed,('regional review drift',k))
            review_overlap(k,rows,protected)
            need(all(x['derivative'] in {pair[1] for pair in SAME_REGION} for x in reviewed),'unknown derivative')
        else:
            need(not intersects(rows,{('DOMAIN-SUFFIX',v) for v in SHARED}),('independent regional contains shared namespace',k))
        suffix={v for t,v in rows if t=='DOMAIN-SUFFIX'}
        need(not any(any(x in suffix for x in tails(v)[t=='DOMAIN-SUFFIX':]) for t,v in rows),'redundant regional row')
        sets[k]=(path,raw,rows)
    for complete,remainder in SAME_REGION:
        full=sets[complete][2];subset=sets[remainder][2]
        entries=set(full);suffix={v for t,v in full if t=='DOMAIN-SUFFIX'}
        need(len(full)>len(subset) and all((t,v) in entries or any(s in suffix for s in tails(v)) for t,v in subset),
             ('remainder not a coverage subset',remainder))
    need(not intersects(sets['mainland-regional'][2],sets['overseas-regional'][2]),'cross-region intersection')
    return r,sets
def existing_domains(files,out):
    for p,d in files.items():
        if d.get('client')!='Loon' or d.get('format')!='combined':continue
        for line in (out/p).read_text(encoding='utf-8-sig').splitlines():
            t,_,v=line.partition(',')
            if t in ('DOMAIN','DOMAIN-SUFFIX'):yield (d['id'],t,v.lower())
def add(info,write,index,core,formats,files,out):
    from build.compile import digest
    r,sets=load(core,existing_domains(files,out))
    cat=index['ai/catalog.json'];primary={'id':'regional-fallback','label':'地区规则与兜底'}
    cat['categories'][primary['id']]=primary['label']
    write(str(LOCK),LOCK.read_text())
    for k,(p,raw,rows) in sets.items():
        title,label=CLASSES[k]; path=str(ROOT/(k+'.list'))
        variant='remainder' if k.endswith('-fallback') else 'standalone'
        partner=k.replace('-fallback','-regional') if variant=='remainder' else k.replace('-regional','-fallback')
        reasons=['optional-special','policy-sensitive','region-boundary']
        cl=dict(primary=primary,categories=[primary],reviewReasons=reasons,role='专项后的地区补集' if variant=='remainder' else '可独立订阅的地区域名',roleEvidence='explicit')
        plain=''.join(t+','+v+'\n' for t,v in rows)
        write(path,plain);write(str(p),raw.decode())
        src=PIN_REGISTRY+r['releaseTag']+'/dlc.dat_plain.yml'
        bulk=dict(license='MIT',version=r['sourceCommit'], sourceUrl=src, sourceCategory=label,
            licensePath='sources/LICENSE.v2fly', matchesPath=path, rowProvenancePath=str(p),
            sha256=digest(plain.encode()),defaultEnabled=False,scope='regional-fallback',requiresReview=True,
            variant=variant,exclusiveWith=[partner],precedence='after explicit policies, before final; never auto-assign policy',
            usage='complements published project specialists; only use when the relevant specialist subscriptions are already loaded'
                if variant=='remainder' else 'use for broad coverage without assuming any private configuration; overlaps specialists intentionally')
        aliases=[title,('Mainland' if label=='GEOLOCATION-CN' else 'Overseas')+
                 (' Remainder' if variant=='remainder' else ' Regional')]
        if variant=='remainder':
            bulk['reviewedOverlaps']=[x for x in json.loads(P('overrides/regional-overlaps.json').read_bytes()) if x['derivative']==k]
        info[k]=dict(aliases=aliases,source='@regional-fallback',count=len(rows),bulk=bulk)
        forms={}
        for client,fmt,part,data in formats(rows):
            out=f'{client}/{fmt}/{k}.'+('yaml' if client in ('Stash','mihomo') else 'list')
            write(out,data,id=k,client=client,format=fmt,count=len(part),license='MIT')
            forms.setdefault(client,{})[fmt]=out
        rec={c:'domain' if c=='Surge' else 'classical' if c in ('Stash','mihomo') else 'combined' for c in forms}
        bucket=f'ai/details/{k[0]}.json'
        detail=dict(kind='special',aliases=aliases,count=len(rows),requiresReview=True,device='unverified',classification=cl,
            coverageBoundary=dict(shape='regional-fallback',business='unverified',device='unverified',depthReviewSuggested=False,evidence='snapshot'),
            recommended=rec,formats=forms,bulk=bulk,sourceReferences={'@regional-fallback':[src]},scope='regional-fallback',matchesPath=path)
        index.setdefault(bucket,dict(schema=1,releaseVersion=cat['releaseVersion'],ids={}))['ids'][k]=detail
        cat['ids'][k]=dict(kind='special',aliases=aliases,count=len(rows),detail=bucket,groups=[],requiresReview=True,primaryCategory=primary['id'],reviewReasons=reasons)
        for a in [k,*aliases]:
            a=unicodedata.normalize('NFKC',a).casefold().strip()
            cat['aliases'][a]=sorted(set(cat['aliases'].get(a,[]))|{k})
        cat['refResolution']['bulkMatches'][k]=path
