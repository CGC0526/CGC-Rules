"""E18: strictly approved standalone routing overlay, not an ownership service.
Do not modify core/service evidence or region-derived admission gates."""
import json,unicodedata
from pathlib import Path
REG=Path('overrides/e18-direct-exact.json')
KEY='cn-business-direct'
HOSTS=('support-cn.samsung.com.cn','www.acer.com.cn','www.ikea.cn','consumer.panasonic.cn')
PARENT='global-reviewed-expanded'
def add(info,write,index,formats,files,out):
    from build.compile import need,host,digest
    raw=REG.read_text();r=json.loads(raw)
    need(r['schema']==1 and r['id']==KEY and r['approvedBy']=='CGC' and r['approvedDate']=='2026-12-27' and r['policy']=='DIRECT' and r['before']=='global-plus' and r['retainExisting'] is True,'E18 approval boundary')
    need(r['baselineSource']=='e100cdf4dcce95643a4deddf84dd9ef6d9d63f12' and r['baselineArtifact']=='7f37b769189b4950716d42c4ef3dbd4681bb7ad3','E18 fixed base')
    need(r['entries']==[dict(type='DOMAIN',host=h,policy='DIRECT',proof='https://'+h) for h in HOSTS] and all(host(h)==h for h in HOSTS),'E18 exact roster')
    rows=[('DOMAIN',h) for h in HOSTS]
    def match(raw,h):
        for line in raw.splitlines():
            t,v=line.split(',')
            if t=='DOMAIN' and v==h or t=='DOMAIN-SUFFIX' and (h==v or h.endswith('.'+v)):return True
        return False
    global_rows=(out/('Loon/combined/'+PARENT+'.list')).read_text()
    mainland_rows=(out/'Loon/combined/mainland-regional.list').read_text()
    need(all(match(global_rows,h) and 'DOMAIN,'+h in mainland_rows.splitlines() for h in HOSTS),'E18 immutable ownership coverage')
    need(KEY not in info,'E18 duplicate ID')
    write(str(REG),raw)
    matches='overrides/e18-direct-exact.list';write(matches,''.join('DOMAIN,'+h+'\n' for h in HOSTS))
    aliases=['中国业务精确直连','CN Business Direct']
    primary={'id':'regional-fallback','label':'地区规则与兜底'}
    reasons=['policy-sensitive','explicit-exact-approval']
    bulk=dict(scope='policy-exact-overlay',variant='standalone',license='MIT',licensePath='LICENSE',matchesPath=matches,rowProvenancePath=str(REG),sha256=digest((''.join('DOMAIN,'+h+'\n' for h in HOSTS)).encode()),defaultEnabled=False,requiresReview=True,exclusiveWith=[],precedence='DIRECT; insert immediately before global-plus (global-reviewed-expanded); retain other order',policy='DIRECT',type='DOMAIN',approval='CGC 2026-12-27')
    info[KEY]=dict(aliases=aliases,source='@e18-direct-exact',count=len(rows),bulk=bulk)
    forms={}
    for client,fmt,part,data in formats(rows):
        path=f'{client}/{fmt}/{KEY}.'+('yaml' if client in ('Stash','mihomo') else 'list')
        write(path,data,id=KEY,client=client,format=fmt,count=len(part),license='MIT')
        forms.setdefault(client,{})[fmt]=path
    rec={c:'domain' if c=='Surge' else 'classical' if c in ('Stash','mihomo') else 'combined' for c in forms}
    cat=index['ai/catalog.json'];cat['categories'][primary['id']]=primary['label']
    bucket='ai/details/c.json'
    detail=dict(kind='special',aliases=aliases,count=len(rows),requiresReview=True,device='unverified',classification=dict(primary=primary,categories=[primary],reviewReasons=reasons,role='精确策略覆盖层',roleEvidence='explicit'),coverageBoundary=dict(shape='exact-only',business='unverified',device='unverified',depthReviewSuggested=False,evidence='CGC explicit approval'),recommended=rec,formats=forms,bulk=bulk,sourceReferences={'@e18-direct-exact':[e['proof'] for e in r['entries']]},scope='policy-exact-overlay',matchesPath=matches,before=[PARENT,'mainland-regional'])
    index.setdefault(bucket,dict(schema=1,releaseVersion=cat['releaseVersion'],ids={}))['ids'][KEY]=detail
    cat['ids'][KEY]=dict(kind='special',aliases=aliases,count=len(rows),detail=bucket,groups=[],requiresReview=True,primaryCategory=primary['id'],reviewReasons=reasons)
    for a in [KEY,*aliases]:
        a=unicodedata.normalize('NFKC',a).casefold().strip()
        cat['aliases'][a]=sorted(set(cat['aliases'].get(a,[]))|{KEY})
    cat['refResolution']['bulkMatches'][KEY]=matches

    # RC: Translate already has a complete two-exact-host provider. Record
    # CGC's intent without adding a duplicate service or mutating its payload.
    p=Path('overrides/rc-translate-direct.json')
    rc=json.loads(p.read_text())
    expected=['translate.googleapis.com','translate.google.com']
    targets=['google','shared-google','google-family','google-suite','global-reviewed-expanded','mainland-regional','overseas-regional']
    need(rc==dict(schema=1,id='translate',approvedBy='CGC',approvedDate='2026-12-27',
        baselineArtifact='56613e930ed9f8c492a70cb6b3c6f5cfb792f67d',policy='DIRECT',
        match='DOMAIN',hosts=expected,before=targets,
        scope='CGC configuration intent; neutral existing provider bytes unchanged; no automatic profile or MITM modification'),
        'RC Translate approval boundary')
    item=cat['ids']['translate'];detail=index[item['detail']]['ids']['translate']
    need([tuple(x) for x in detail['matches']]==[('DOMAIN',h) for h in expected] and all(t in cat['ids'] for t in targets),
        'RC exact Translate roster / ordering')
    intent=dict(policy='DIRECT',scope='CGC configuration intent',exactHosts=expected,before=targets,
        automatic=False,mitmChanges=False,approvalPath=str(p))
    info['translate']['policyIntent']=intent
    detail['policyIntent']=intent
    write(str(p),p.read_text())
