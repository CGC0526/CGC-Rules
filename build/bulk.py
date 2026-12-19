"""Isolated full upstream exact-domain filter; never part of implicit routing."""
import gzip,json,re,hashlib,io
from pathlib import Path as P
KEY='ads-hagezi-light'
ROOT=P('sources/bulk')
RAW='sources/bulk/hagezi-light.txt'
GPL='sources/bulk/LICENSE.hagezi'
LOCK='sources/bulk/lock.json'
def digest(b):return hashlib.sha256(b).hexdigest()
def require(ok,msg):
    if not ok:raise ValueError(msg)
def parse(raw):
    from build.compile import host
    require(len(raw)<8_000_000,'bulk input too large')
    lines=raw.decode('utf-8').splitlines()
    values=[]
    for line in lines:
        if line.startswith('#') or not line:continue
        require('.' in line and host(line)==line,'invalid exact domain '+line)
        values.append(line)
    count=re.search(r'^# Number of entries: (\d+)$',raw.decode(),re.M)
    ver=re.search(r'^# Version: (\S+)$',raw.decode(),re.M)
    require(count and ver and len(values)==len(set(values))==int(count[1]) and len(values)>0,'upstream count/duplicate/version')
    require('# Syntax: Domains (without subdomains)' in lines,'upstream syntax changed')
    return values,ver[1]
def load():
    r=json.loads(P(LOCK).read_text())
    require(r['id']==KEY and r['license']=='GPL-3.0' and re.fullmatch('[0-9a-f]{40}',r['commit']),'bulk identity')
    base='https://raw.githubusercontent.com/hagezi/dns-blocklists/'
    require(r['sourceUrl']==base+r['commit']+'/wildcard/light-onlydomains.txt' and r['licenseSourceUrl']==base+r['commit']+'/LICENSE' and r['liveUrl']==base+'main/wildcard/light-onlydomains.txt' and r['licenseUrl']==base+'main/LICENSE','bulk URL')
    with gzip.open(ROOT/'hagezi-light.txt.gz','rb') as f:raw=f.read(8_000_001)
    license=P(GPL).read_bytes()
    require(digest(raw)==r['sha256'] and digest(license)==r['licenseSha256'],'bulk digest')
    values,version=parse(raw)
    require(version==r['version'] and len(values)==r['count'],'bulk metadata')
    protected=set(P('overrides/protect.txt').read_text().splitlines())
    require(not protected.intersection(values),'protected exact host in upstream; manual review required')
    return r,raw,license,values
def add(info,catalog,write,files,formats,core):
    r,raw,license,values=load()
    rows=[('DOMAIN',v) for v in values]
    exact={v for rr in core.values() for t,v in rr if t=='DOMAIN'}
    suffix={v for rr in core.values() for t,v in rr if t=='DOMAIN-SUFFIX'}
    intersect=sum(v in exact or any('.'.join(v.split('.')[i:]) in suffix for i in range(len(v.split('.')))) for v in values)
    info[KEY]=dict(aliases=['HaGeZi Light','HaGeZi Multi LIGHT','HaGeZi 基础广告过滤'],source='@hagezi-light',count=len(values),
        bulk=dict(license=r['license'],version=r['version'],sourceUrl=r['sourceUrl'],licensePath=GPL,matchesPath=RAW,sha256=r['sha256'],intersectionCount=intersect,defaultEnabled=False,scope='exact',requiresReview=True))
    write(RAW,raw.decode())
    write(GPL,license.decode())
    write(LOCK,P(LOCK).read_text())
    for c,f,part,data in formats(rows):
        path=f'{c}/{f}/{KEY}.'+('yaml' if c in ('Stash','mihomo') else 'list')
        write(path,data,id=KEY,client=c,format=f,count=len(part),license=r['license'])
    print('isolated bulk',len(rows),'exact domains,',intersect,'intersect core (not automatically combined)')
def ai_entry(info,files,index):
    v=info[KEY];cat=index['ai/catalog.json'];bucket='ai/details/h.json'
    forms={}
    for p,d in files.items():
        if d.get('id')==KEY:forms.setdefault(d['client'],{})[d['format']]=p
    primary={'id':'bulk-filter','label':'大型独立过滤包'}
    reasons=['optional-special','bulk-third-party-filter']
    classification=dict(primary=primary,categories=[primary],reviewReasons=reasons,role='第三方精确域名过滤',roleEvidence='explicit')
    meta=dict(kind='special',aliases=v['aliases'],count=v['count'],requiresReview=True,device='unverified',classification=classification,
        coverageBoundary=dict(shape='bulk-exact',business='unverified',device='unverified',depthReviewSuggested=False,evidence='snapshot'),
        recommended={c:'domain' if c=='Surge' else 'classical' if c in ('Stash','mihomo') else 'combined' for c in forms},
        formats=forms,bulk=v['bulk'],sourceReferences={'@hagezi-light':[v['bulk']['sourceUrl']]},scope='exact',matchesPath=RAW)
    index.setdefault(bucket,dict(schema=1,releaseVersion=cat['releaseVersion'],ids={}))['ids'][KEY]=meta
    cat['categories'][primary['id']]=primary['label']
    cat['ids'][KEY]=dict(kind='special',aliases=v['aliases'],count=v['count'],detail=bucket,groups=[],requiresReview=True,primaryCategory=primary['id'],reviewReasons=reasons)
    import unicodedata
    for a in [KEY,*v['aliases']]:
        a=unicodedata.normalize('NFKC',a).casefold().strip()
        cat['aliases'][a]=sorted(set(cat['aliases'].get(a,[]))|{KEY})
    cat['refResolution']['bulkMatches']={KEY:RAW}
    cat['selection']['bulk']='Separate optional exact filter; verify matchesPath against manifest. Not part of service reverse index or default routing.'
