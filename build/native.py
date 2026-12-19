"""Full upstream native semantics. Excluded from core ownership and implicit policy."""
import ipaddress,json,re,hashlib,datetime
from collections import Counter
from pathlib import Path as P
KEY='sukka-reject-ip'
RAW='sources/native/sukka-reject-ip.txt'
LICENSE='sources/native/LICENSE.sukka'
LOCK='sources/native/lock.json'
def digest(x):return hashlib.sha256(x).hexdigest()
def require(ok,msg):
    if not ok:raise ValueError(msg)
def parse(raw):
    require(0<len(raw)<2_000_000,'source size')
    text=raw.decode('utf-8')
    require('# License: AGPL 3.0' in text and '# GitHub: https://github.com/SukkaW/Surge' in text,'source identity')
    version=re.search(r'^# Last Updated: (\S+)$',text,re.M)
    count=re.search(r'^# Size: (\d+)$',text,re.M)
    require(version and count,'header metadata')
    datetime.datetime.fromisoformat(version[1].replace('Z','+00:00'))
    lines=[x for x in text.splitlines() if x and not x.startswith('#')]
    require(lines and len(lines)==len(set(lines))==int(count[1]),'count or duplicates')
    for line in lines:
        parts=line.split(',');require(len(parts) in (2,3) and (len(parts)==2 or parts[2]=='no-resolve'),line)
        t,v=parts[:2]
        if t=='IP-ASN':require(v.isdecimal() and str(int(v))==v and 0<int(v)<=4294967295,line)
        else:
            n=ipaddress.ip_network(v,strict=True)
            require(t==('IP-CIDR' if n.version==4 else 'IP-CIDR6'),line)
    return lines,version[1]
def load():
    r=json.loads(P(LOCK).read_text());raw=P(RAW).read_bytes();lic=P(LICENSE).read_bytes()
    require(r['id']==KEY and r['license']=='AGPL-3.0' and r['liveUrl']=='https://ruleset.skk.moe/List/ip/reject.conf' and r['licenseUrl']=='https://raw.githubusercontent.com/SukkaW/Surge/master/LICENSE','identity')
    require(digest(raw)==r['sha256'] and digest(lic)==r['licenseSha256'],'digest')
    lines,version=parse(raw)
    require(len(lines)==r['count'] and version==r['version'],'locked version')
    return r,raw,lic,lines
def stats(lines):
    types=Counter(x.split(',')[0] for x in lines)
    noResolve=sum(x.endswith(',no-resolve') for x in lines)
    nonpublic=sum(not ipaddress.ip_network(x.split(',')[1]).is_global for x in lines if not x.startswith('IP-ASN,'))
    return dict(types=dict(types),noResolve=noResolve,nonpublic=nonpublic)
def intersections(core,lines):
    # ASN resolution depends on client database, so only compare literal IP ranges.
    def bounds(v):
        n=ipaddress.ip_network(v);return (n.version,int(n.network_address),int(n.broadcast_address))
    native=[bounds(x.split(',')[1]) for x in lines if not x.startswith('IP-ASN,')]
    hits={}
    for k,rows in core.items():
        nets=[bounds(v) for t,v in rows if t.startswith('IP-')]
        if nets:
            count=sum(any(a==b and lo<=hi2 and lo2<=hi for b,lo2,hi2 in nets) for a,lo,hi in native)
            if count:hits[k]=count
    return hits
def add(info,write,files,index,core):
    r,raw,lic,lines=load()
    bulk=dict(license=r['license'],version=r['version'],sourceUrl=r['sourceUrl'],licensePath=LICENSE,matchesPath=RAW,sha256=r['sha256'],defaultEnabled=False,scope='native-ip-asn',requiresReview=True,
        statistics=stats(lines),literalCoreIntersections=intersections(core,lines),asnIntersections='unverified-client-database',compatibility={'Surge':'source-identical','Loon':'documented-syntax-device-pending','Stash':'documented-classical-device-pending','mihomo':'classical-core-test-required','Shadowrocket':'native-syntax-device-pending'})
    info[KEY]=dict(aliases=['Sukka IP 拒绝','Sukka Anti Bogus Domain','Sukka 恶意 IP 专项'],source='@sukka-reject-ip',count=len(lines),bulk=bulk)
    for p,b in ((RAW,raw),(LICENSE,lic),(LOCK,P(LOCK).read_bytes())):write(p,b.decode())
    # Surge identical bytes, all other outputs keep exact line and option order.
    plain=raw.decode()
    yaml='payload:\n'+''.join('  - "'+v+'"\n' for v in lines)
    forms={}
    for client,fmt in [('Surge','combined'),('Surge','ip'),('Loon','combined'),('Loon','ip'),('Shadowrocket','combined'),('Stash','classical'),('mihomo','classical')]:
        p=f'{client}/{fmt}/{KEY}.'+('yaml' if fmt=='classical' else 'list')
        write(p,yaml if fmt=='classical' else plain,id=KEY,client=client,format=fmt,count=len(lines),license=r['license'])
        forms.setdefault(client,{})[fmt]=p
    cat=index['ai/catalog.json'];bucket='ai/details/s.json';primary={'id':'native-security-filter','label':'原生网络安全专项'}
    reasons=['optional-special','native-ip-asn','dns-options','third-party-filter']
    cl=dict(primary=primary,categories=[primary],reviewReasons=reasons,role='原生 IP / ASN 拒绝专项',roleEvidence='explicit')
    recommended={c:'classical' if c in ('Stash','mihomo') else 'combined' for c in forms}
    v=info[KEY]
    detail=dict(kind='special',aliases=v['aliases'],count=v['count'],requiresReview=True,device='unverified',
        classification=cl,coverageBoundary=dict(shape='native-ip-asn',business='unverified',device='unverified',depthReviewSuggested=False,evidence='snapshot'),
        recommended=recommended,formats=forms,bulk=bulk,sourceReferences={'@sukka-reject-ip':[r['sourceUrl'],r['liveUrl']]},scope='native-ip-asn',matchesPath=RAW)
    index.setdefault(bucket,dict(schema=1,releaseVersion=cat['releaseVersion'],ids={}))['ids'][KEY]=detail
    cat['categories'][primary['id']]=primary['label']
    cat['ids'][KEY]=dict(kind='special',aliases=v['aliases'],count=v['count'],detail=bucket,groups=[],requiresReview=True,primaryCategory=primary['id'],reviewReasons=reasons)
    import unicodedata
    for a in [KEY,*v['aliases']]:
        a=unicodedata.normalize('NFKC',a).casefold().strip()
        cat['aliases'][a]=sorted(set(cat['aliases'].get(a,[]))|{KEY})
    cat['refResolution']['bulkMatches'][KEY]=RAW
    cat['selection']['bulk']='Optional independent filters. Read validated matchesPath; native-ip-asn requires client DNS/ASN database and must not be treated as exact domain or CIDR-only.'
    print('native isolated',KEY,len(lines),stats(lines))
