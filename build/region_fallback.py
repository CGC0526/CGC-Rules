"""Opt-in regional remainders. No membership in the core ownership graph."""
import json,re,unicodedata
from pathlib import Path as P
ROOT=P('sources/region-fallback')
LOCK=ROOT/'lock.json'
CLASSES={'mainland-fallback':('国内兜底','GEOLOCATION-CN'), 'overseas-fallback':('海外兜底','GEOLOCATION-!CN')}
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
def load(core, existing=()):
    from build.compile import host,digest,need
    r=json.loads(LOCK.read_text())
    need(r['schema']==1 and r['license']=='MIT' and r['policy']=='optional-region-fallback-v1','region lock')
    need(re.fullmatch('[a-f0-9]{40}',r['sourceCommit']),'region source lock')
    need(re.fullmatch('[0-9]{14}',r['releaseTag']) and all(re.fullmatch('[a-f0-9]{64}',r[k]) for k in ('exportSha256','pslSha256','licenseSha256')),'region source metadata')
    need(digest(P('sources/LICENSE.v2fly').read_bytes())==r['licenseSha256'],'region license')
    need(r['sets'].keys()==CLASSES.keys(),'region set inventory')
    protected=({(t,v) for rows in core.values() for t,v in rows if t in ('DOMAIN','DOMAIN-SUFFIX')}
               |{('DOMAIN-SUFFIX',v) for v in SHARED}|{('DOMAIN',v) for v in CHECK_HOSTS}|set(existing))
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
        need(not intersects(rows,protected),('regional overlaps protected',k,sorted(intersects(rows,protected))[:6]))
        suffix={v for t,v in rows if t=='DOMAIN-SUFFIX'}
        need(not any(any(x in suffix for x in tails(v)[t=='DOMAIN-SUFFIX':]) for t,v in rows),'redundant regional row')
        sets[k]=(path,raw,rows)
    need(not intersects(sets['mainland-fallback'][2],sets['overseas-fallback'][2]),'cross-region intersection')
    return r,sets
def existing_domains(files,out):
    for p,d in files.items():
        if d.get('client')!='Loon' or d.get('format')!='combined':continue
        for line in (out/p).read_text(encoding='utf-8-sig').splitlines():
            t,_,v=line.partition(',')
            if t in ('DOMAIN','DOMAIN-SUFFIX'):yield (t,v.lower())
def add(info,write,index,core,formats,files,out):
    from build.compile import digest
    r,sets=load(core,existing_domains(files,out))
    cat=index['ai/catalog.json'];primary={'id':'regional-fallback','label':'可选地区兜底'}
    cat['categories'][primary['id']]=primary['label']
    write(str(LOCK),LOCK.read_text())
    for k,(p,raw,rows) in sets.items():
        title,label=CLASSES[k]; path=str(ROOT/(k+'.list'))
        reasons=['optional-special','policy-sensitive','region-boundary']
        cl=dict(primary=primary,categories=[primary],reviewReasons=reasons,role='地区域名兜底',roleEvidence='explicit')
        plain=''.join(t+','+v+'\n' for t,v in rows)
        write(path,plain);write(str(p),raw.decode())
        src=PIN_REGISTRY+r['releaseTag']+'/dlc.dat_plain.yml'
        bulk=dict(license='MIT',version=r['sourceCommit'], sourceUrl=src, sourceCategory=label,
            licensePath='sources/LICENSE.v2fly', matchesPath=path, rowProvenancePath=str(p),
            sha256=digest(plain.encode()),defaultEnabled=False,scope='regional-fallback',requiresReview=True,
            precedence='after local/explicit service subscriptions and before final fallback; never auto-assign policy')
        aliases=[title,'Mainland Fallback' if label=='GEOLOCATION-CN' else 'Overseas Fallback']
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
