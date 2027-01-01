"""Isolated, source-locked compatibility inputs. Do not conflate primary service ownership."""
import base64,gzip,json,re,hashlib,ipaddress
from collections import Counter
from pathlib import Path as P
LOCK='sources/compat/lock.json'
PROJECTS='sources/compat/source-projects.json'
SNAPSHOT='sources/compat/snapshot.json.gz'
TYPES={'DOMAIN','DOMAIN-SUFFIX','DOMAIN-KEYWORD','DOMAIN-WILDCARD','IP-CIDR','IP-CIDR6','IP-ASN','USER-AGENT','PROCESS-NAME','URL-REGEX'}
COMMON={'DOMAIN','DOMAIN-SUFFIX','IP-CIDR','IP-CIDR6'}
def digest(b):return hashlib.sha256(b).hexdigest()
def require(ok,msg):
    if not ok:raise ValueError(msg)
def raw_lines(b):
    require(0<len(b)<=8_000_000,'size')
    require(b'\0' not in b,'NUL')
    return [x.strip() for x in b.decode('utf-8-sig').splitlines() if x.strip() and not x.lstrip().startswith(('#','//',';'))]
def host(v):
    require(v and len(v)<=253 and v.isascii() and not any(c in v for c in ' /:\\?#@,') and not v.startswith('.') and not v.endswith('.') and '..' not in v,v)
def parse(raw,kind):
    lines=raw_lines(raw);require(lines,'empty')
    records=[]
    for l in lines:
        require(len(l)<8192 and not any(ord(c)<32 for c in l),'control')
        if kind=='DOMAIN-SET':
            suffix=l.startswith('.')
            v=l[1:] if suffix else l
            host(v);require('*' not in v and '?' not in v,l)
            records.append(('DOMAIN-SUFFIX' if suffix else 'DOMAIN',v,()))
        else:
            require(kind=='RULE-SET',kind)
            t,sep,v=l.partition(',');require(sep and t in TYPES and v,l)
            opts=()
            if t in ('IP-CIDR','IP-CIDR6','IP-ASN'):
                val,comma,opt=v.partition(',')
                require(not comma or opt=='no-resolve',l)
                v=val;opts=(opt,) if comma else ()
                if t=='IP-ASN':require(v.isdecimal() and 0<int(v)<2**32,l)
                else:
                    n=ipaddress.ip_network(v,strict=True);require(t==('IP-CIDR' if n.version==4 else 'IP-CIDR6'),l)
            elif t in ('DOMAIN','DOMAIN-SUFFIX','DOMAIN-KEYWORD','DOMAIN-WILDCARD'):
                require(',' not in v,l)
                if t in ('DOMAIN','DOMAIN-SUFFIX'):host(v)
            else:require(v and not any(c in v for c in '\r\n'),l)
            records.append((t,v,opts))
    return lines,records
def types(records):return dict(Counter(x[0] for x in records))
def semantic(records):
    # Pure domains are equivalent unordered OR predicates; preserve order/options for all other classes.
    if all(t in ('DOMAIN','DOMAIN-SUFFIX') and not opts for t,v,opts in records):
        records=sorted(set(records))
    return digest(json.dumps(records,ensure_ascii=False,separators=(',',':')).encode())
def unpack():
    with gzip.open(SNAPSHOT,'rb') as f:raw=f.read(16_000_001)
    require(len(raw)<=16_000_000,'snapshot limit')
    return {k:base64.b64decode(v,validate=True) for k,v in json.loads(raw).items()}
def load():
    lock=json.loads(P(LOCK).read_text());projects=json.loads(P(PROJECTS).read_text());snaps=unpack()
    require(set(snaps)=={k for k,r in lock.items() if not r['reusePath']},'snapshot inventory')
    for name,p in projects.items():
        if 'licensePath' in p:
            require(p['licensePath'].startswith('sources/compat/licenses/') and digest(P(p['licensePath']).read_bytes())==p['licenseSha256'],name)
    for k,r in lock.items():
        require(re.fullmatch('[a-z0-9-]+',k) and r['project'] in projects,k)
        if k=='equivalent-ads-hagezi-light-hagezi':
            # This selector aliases the already-reviewed official bulk input, not a mutable CDN mirror.
            bulk=json.loads(P('sources/bulk/lock.json').read_text())
            require((r['liveUrl'],r['sourceUrl'],r['sourceRevision'],r['sha256'],r['count'])==
                    (bulk['liveUrl'],bulk['sourceUrl'],bulk['commit'],bulk['sha256'],bulk['count']),(k,'official bulk lock mismatch'))
            if 'authority' in bulk:
                from build.hagezi import validate_alias
                validate_alias(bulk,r,projects[r['project']])
            elif bulk.get('transport')=='gitlab-official-mirror':
                project=projects[r['project']]
                root='https://gitlab.com/hagezi/mirror/-/raw/'
                require(r['project']=='hagezi/dns-blocklists' and r['ref']=='main'
                        and r['path']=='dns-blocklists/wildcard/light-onlydomains.txt'
                        and r['pinnedExact'] is True and r['reusePath']=='Surge/domain/ads-hagezi-light.list'
                        and project['repository']=='https://gitlab.com/hagezi/mirror'
                        and project['refs']=={'main':bulk['commit']}
                        and project['licenseLiveUrl']==bulk['licenseUrl']
                        and project['licenseSourceUrl']==bulk['licenseSourceUrl']
                        and project['licenseSha256']==bulk['licenseSha256']
                        and project['documentation']==root+bulk['commit']+'/README.md'
                        and project['documentationLiveUrl']==root+'main/README.md'
                        and project['declaredRepositoryLicense']=='GPL-3.0',
                        (k,'official mirror provenance mismatch'))
        else:
            require(r['liveUrl'].startswith(('https://cdn.jsdelivr.net/gh/','https://ruleset.skk.moe/List/')),k)
        native=r.get('nativeClient','Surge')
        require(native in ('Surge','Loon'),(k,'native client'))
        if native=='Loon':
            require(k.startswith('compat-loon-') and not r['reusePath'] and r['ruleType']=='RULE-SET' and r['pinnedExact'],k)
            require(r['outputPath']==f'Loon/combined/{k}.list',k)
        if not r['reusePath']:
            b=snaps[k];require(digest(b)==r['sha256'],k)
            ls,rs=parse(b,r['ruleType'])
            require(len(ls)==r['count'] and digest(('\n'.join(ls)+'\n').encode())==r['selectorSha256'],k)
            if native=='Loon':require(all(t in COMMON|{'DOMAIN-KEYWORD','URL-REGEX'} for t,v,o in rs),(k,'unverified Loon predicate'))
            expected={'DOMAIN-SET':len(rs)} if r['ruleType']=='DOMAIN-SET' else types(rs)
            require(expected==r['types'],k)
    return lock,projects,snaps
def forms(r,raw,rs):
    # Native Surge output is always byte-identical. Other clients only when every
    # predicate is in the common static grammar; no dropping native features.
    kind=r['ruleType']
    if r.get('nativeClient')=='Loon':
        yield 'Loon','combined',raw
        return
    yield 'Surge','domain' if kind=='DOMAIN-SET' else 'combined',raw
    if not all(t in COMMON for t,v,o in rs):return
    lines=[','.join([t,v,*o]) for t,v,o in rs]
    plain=('\n'.join(lines)+'\n').encode()
    if kind=='DOMAIN-SET':yield 'Surge','combined',plain
    for c in ('Loon','Shadowrocket'):yield c,'combined',plain
    for c in ('Stash','mihomo'):
        yield c,'classical',('payload:\n'+''.join('  - '+json.dumps(l,ensure_ascii=False)+'\n' for l in lines)).encode()
def add(info,write,files,index,out):
    lock,projects,snaps=load()
    from build.geox_primary import verify_locked
    verify_locked(lock,snaps,out,write)
    write(LOCK,P(LOCK).read_text());write(PROJECTS,P(PROJECTS).read_text())
    for p in sorted(P('sources/compat/licenses').glob('*.txt')):write(str(p),p.read_bytes().decode('utf-8'))
    cat=index['ai/catalog.json'];category={'id':'upstream-compatible','label':'上游原生兼容订阅'}
    cat['categories'][category['id']]=category['label']
    import unicodedata
    for k,r in lock.items():
        if r['reusePath']:
            path=r['reusePath'];require(path in files,k)
            raw=(out/path).read_bytes()
            source_lines,rr=parse(raw,r['ruleType'])
            # Existing retained selectors: canonical same OR domain set or same native lines.
            if r['ruleType']=='DOMAIN-SET' or not all(t in ('DOMAIN','DOMAIN-SUFFIX') for t,v,o in rr):
                require(digest(('\n'.join(source_lines)+'\n').encode())==r['selectorSha256'],('reused native drift',k))
            else:
                require(semantic(rr)==r['semanticSha256'],('reused domain drift',k))
            continue
        raw=snaps[k];_,rs=parse(raw,r['ruleType'])
        rawpath='sources/compat/data/'+k+'.txt'
        write(rawpath,raw.decode('utf-8'))
        project=projects[r['project']]
        label=r['path'].split('/')[-1].rsplit('.',1)[0]
        aliases=[label+' · '+r['project'].split('/')[0]+' 兼容原版',k]
        native=r.get('nativeClient','Surge'); scope=native.lower()+'-native'
        bulk=dict(scope=scope,sourceUrl=r['sourceUrl'],sourceRevision=r['sourceRevision'],sourceProject=r['project'],matchesPath=rawpath,sha256=r['sha256'],version=r['sourceRevision'] or r['sha256'][:12],license=project['declaredRepositoryLicense'],defaultEnabled=False,requiresReview=True,ruleType=r['ruleType'],types=r['types'],pinnedExact=r['pinnedExact'])
        if 'licensePath' in project:bulk['licensePath']=project['licensePath']
        info[k]=dict(aliases=aliases,source='@'+k,count=r['count'],bulk=bulk)
        fm={}
        for c,f,b in forms(r,raw,rs):
            pth=f'{c}/{f}/{k}.'+('yaml' if f=='classical' else 'list')
            write(pth,b.decode('utf-8'),id=k,client=c,format=f,count=r['count'],license=bulk['license'])
            fm.setdefault(c,{})[f]=pth
        bulk['availableClients']=sorted(fm)
        require(fm[native]['domain' if r['ruleType']=='DOMAIN-SET' else 'combined']==r['outputPath'],k)
        reasons=['optional-special','upstream-original-compatibility','native-predicate-review']
        cl=dict(primary=category,categories=[category],reviewReasons=reasons,role='来源原生语义兼容',roleEvidence='explicit')
        recommended={c:('domain' if c=='Surge' and r['ruleType']=='DOMAIN-SET' else 'classical' if c in ('Stash','mihomo') else 'combined') for c in fm}
        detail=dict(kind='special',aliases=aliases,count=r['count'],requiresReview=True,device='unverified',classification=cl,coverageBoundary=dict(shape='source-native',business='unverified',device='unverified',depthReviewSuggested=False,evidence='snapshot'),recommended=recommended,formats=fm,bulk=bulk,sourceReferences={'@'+k:[r['sourceUrl'],r['liveUrl'],project['repository']]},scope=scope,matchesPath=rawpath)
        bucket='ai/details/c.json'
        index.setdefault(bucket,dict(schema=1,releaseVersion=cat['releaseVersion'],ids={}))['ids'][k]=detail
        cat['ids'][k]=dict(kind='special',aliases=aliases,count=r['count'],detail=bucket,groups=[],requiresReview=True,primaryCategory=category['id'],reviewReasons=reasons)
        for alias in [k,*aliases]:
            a=unicodedata.normalize('NFKC',alias).casefold().strip()
            cat['aliases'][a]=sorted(set(cat['aliases'].get(a,[]))|{k})
        cat['refResolution']['bulkMatches'][k]=rawpath
    cat['refResolution']['compatibilityRegistry']=LOCK
    cat['selection']['compatibility']='Separate reviewed upstream variants; preserve native policy, type, order and options. Use only offered formats; missing client means no verified equivalent. Do not auto-add or merge with ordinary services.'
    print('compatibility',len(snaps),'dedicated source variants',len(lock)-len(snaps),'reused paths')
