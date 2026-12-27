"""Compile only reviewed selectors. No network or external dependencies."""
import hashlib,ipaddress,json,re,sys,shutil,subprocess,datetime
from pathlib import Path as P
from itertools import combinations
D,S,I,V='DOMAIN','DOMAIN-SUFFIX','IP-CIDR','IP-CIDR6'
out=P('dist')
def need(ok,msg):
    if not ok: raise ValueError(msg)
def digest(b): return hashlib.sha256(b).hexdigest()
def read(p): return json.loads(P(p).read_text())
def host(s):
    need(s.isascii() and len(s)<=253 and s==s.lower(),s)
    for a in s.split('.'):
        need(re.fullmatch('[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?',a),s)
        if a.startswith('xn--'): need(a.encode().decode('idna').encode('idna').decode()==a,a)
    need(not s.split('.')[-1].isdigit(),s)
    return s
def net(v):
    n=ipaddress.ip_network(v,strict=True)
    need(str(n)==v,v)
    return (I if n.version==4 else V,v)
def covers(a,b):
    t,v=a; u,w=b
    if t in (I,V): return t==u and ipaddress.ip_network(w).subnet_of(ipaddress.ip_network(v))
    return u in (D,S) and (a==b or t==S and (w==v or w.endswith('.'+v)))
def network_sources():
    path=P('sources/network-lock.json')
    return read(path) if path.exists() else {}
def network_rows(key,record):
    if 'licensePath' in record:
        need(record['licensePath'].startswith('sources/network-data/') and digest(P(record['licensePath']).read_bytes())==record['licenseSha256'],key)
    raw=P(record['path']).read_bytes()
    need(record['path'].startswith('sources/network-data/') and digest(raw)==record['sha256'],key)
    if record['format']=='voice-json':
        doc=json.loads(raw)
        need(doc['creationTime']==record['version'],key)
        values=[next(iter(x.values())) for x in doc['prefixes'] if len(x)==1 and set(x)<= {'ipv4Prefix','ipv6Prefix'}]
        need(len(values)==len(doc['prefixes']),key)
    elif record['format']=='bogus-nxdomain':
        values=[]
        for line in raw.decode().splitlines():
            if not line.strip() or line.lstrip().startswith('#'):continue
            need(line.startswith('bogus-nxdomain='),key)
            value=line.split('=',1)[1].split('#',1)[0].strip()
            need('/' not in value,key)
            values.append(str(ipaddress.ip_network(value)))
        protected={'1.1.1.1','1.0.0.1','8.8.8.8','8.8.4.4','9.9.9.9','149.112.112.112','223.5.5.5','223.6.6.6','114.114.114.114','119.29.29.29','2606:4700:4700::1111','2001:4860:4860::8888'}
        need(not {str(ipaddress.ip_network(v).network_address) for v in values}&protected,'protected DNS server')
    else:
        need(record['format']=='lines',key)
        values=raw.decode().splitlines()
    need(values and len(values)==len(set(values)),key)
    chosen=values if record['selection']=='all' else record['selection']
    need(chosen and len(chosen)==len(set(chosen)) and set(chosen)<=set(values),key)
    rows=[net(x) for x in chosen]
    need(all(ipaddress.ip_network(x).is_global for _,x in rows),key)
    return rows
def validate_portal(key, rows, proof, refs):
    home = proof['homepage']
    extra = proof['endpoints']
    need(home not in extra and 'https://'+home+'/' in refs, ('homepage',key))
    need(set(rows)=={(D,h) for h in [home,*extra]}, ('portal scope',key))
    for name,url in extra.items():
        need(url.startswith('https://') and url in refs, ('endpoint proof',key,name))

def supplement(key, item, evidence, tests):
    """An explicit, independently reviewed host. Never relax primary membership."""
    from urllib.parse import urlsplit
    need(set(item)=={'host','purpose','proof','reviewed','ownership'},key)
    name=host(item['host'])
    source='@exact-'+key+'-'+name
    proof=item['proof']
    url=urlsplit(proof)
    need(url.scheme=='https' and url.hostname and not url.username and not url.password
         and evidence.get(source)==[proof],('unregistered proof',key,name))
    need(item['ownership']=='dedicated' and item['purpose'].strip(),('shared or unclassified',name))
    need(datetime.date.fromisoformat(item['reviewed']).isoformat()==item['reviewed'],name)
    yes,no=tests.get(key,([],[]))
    need(name in yes and 'sub.'+name in no and name+'.invalid' in no,('missing cases',name))
    return name,source

def load():
    lock=read('sources/lock.json')
    for p,h in lock['hashes'].items(): need(digest(P(p).read_bytes())==h,p)
    evidence=read('overrides/evidence.json')
    services={}; info={}; records=[]; network_lock=network_sources(); network_used=set()
    for line in P('rules/services.tsv').read_text().splitlines():
        k,aliases,src,*values=line.split()
        need(k not in services and re.fullmatch('[a-z0-9-]+',k) and values,line)
        rows=services[k]=[]
        info[k]=dict(aliases=aliases.split('|'),source=src)
        if src.startswith('@'): need(src in evidence,src)
        else:
            path='sources/data/'+src
            need(path in lock['hashes'],path)
            items={x.split()[0] for x in P(path).read_text().splitlines() if x.strip() and not x.startswith('#')}
        if values==['@network']:
            need(src=='@'+k and k in network_lock,k)
            rows.extend(network_rows(k,network_lock[k]));network_used.add(k)
            values=[]
        for val in values:
            t=D if val.startswith('=') else S
            v=host(val.removeprefix('='))
            if not src.startswith('@'):need(v in items or t==D and 'full:'+v in items,(src,v))
            rows.append((t,v))
        if k in ('lan','telegram'):
            rows.extend(net(x) for x in P('overrides/lan.txt' if k=='lan' else 'sources/telegram.txt').read_text().splitlines())
        for t,v in rows:
            source=('telegram.txt' if k=='telegram' and t in (I,V) else src)
            records.append(dict(owner=k,type=t,value=v,options=[],source=source,version=network_lock[k]['version'] if k in network_used else lock['commit'] if not source.startswith('@') and source!='telegram.txt' else lock['retrieved'],status='reviewed'))
    need(network_used==set(network_lock),'unused network lock')
    extras=read('overrides/exact-additions.json')
    registered=set()
    cases=read('tests/standalone.json')
    for key,items in extras.items():
        need(key in services and not info[key]['source'].startswith('@') and items,key)
        for item in items:
            name,source=supplement(key,item,evidence,cases)
            need(source not in registered,source)
            registered.add(source)
            services[key].append((D,name))
            records.append(dict(owner=key,type=D,value=name,options=[],source=source,
                                version=item['reviewed'],status='reviewed'))
        info[key]['exactAdditions']=items
    need(registered=={k for k in evidence if k.startswith('@exact-')},'orphan supplement evidence')
    order_index={owner:i for i,owner in enumerate(read('profiles/order.json'))}
    collisions=[]
    def shared(a,b,value):
        need(a!=b,('duplicate within one set',a,value))
        first,last=sorted([a,b],key=order_index.__getitem__)
        collisions.append([first,value,last,value])
    flat=[(k,a) for k,rows in services.items() for a in rows]
    # Suffix lookups only need the ancestors at label boundaries.
    domain_index={}
    networks=[]
    for k,(typ,value) in flat:
        if typ in (I,V):
            networks.append((k,(typ,value)))
            continue
        owners=domain_index.setdefault((typ,value),[])
        for prior in owners:
            shared(prior,k,value)
        owners.append(k)
    for (typ,value),owners in domain_index.items():
        labels=value.split('.')
        for offset in range(0 if typ==D else 1,len(labels)):
            parent='.'.join(labels[offset:])
            for j in domain_index.get((S,parent),[]):
                for k in owners:
                    need(k!=j,('redundant child',k,value,parent))
                    collisions.append([k,value,j,parent])
    # CIDR ranges are either nested or disjoint. Sort outer networks before
    # inner at equal starts; active stack contains precisely enclosing ranges.
    parsed=[(t,int(n.network_address),-int(n.broadcast_address),k,v) for k,(t,v) in networks for n in [ipaddress.ip_network(v)]]
    active=[]
    for typ,start,negative_end,k,v in sorted(parsed):
        end=-negative_end
        while active and (active[-1][0]!=typ or active[-1][1]<start):active.pop()
        for _,parent_end,j,w in active:
            need(end<=parent_end,('CIDR overlap',v,w))
            if v==w:
                shared(k,j,v)
                continue
            need(k!=j,('same owner or duplicate CIDR',k,j,v,w))
            collisions.append([k,v,j,w])
        active.append((typ,end,k,v))
    return services,info,records,sorted(collisions)
def formats(rows):
    dom=[a for a in rows if a[0] in (D,S)]
    ip=[a for a in rows if a[0] in (I,V)]
    for c in ('Surge','Loon','Shadowrocket','Stash','mihomo'):
        yaml=c in ('Stash','mihomo')
        specs=[('classical' if yaml else 'combined',rows)]
        if c=='Surge':specs+=[('domain',dom),('non-ip',dom),('ip',ip)]
        if c=='Loon' and ip:specs+=[('non-ip',dom),('ip',ip)]
        if yaml:specs+=[('domain',dom),('ipcidr',ip)]
        for fmt,part in specs:
            if not part:continue
            lines=[]
            for t,v in part:
                if fmt=='domain': line=(('+.' if yaml else '.') if t==S else '')+v
                elif fmt=='ipcidr': line=v
                else: line=t+','+v
                lines.append('  - "'+line+'"' if yaml else line)
            yield c,fmt,part,('payload:\n' if yaml else '')+'\n'.join(lines)+'\n'
def reduce_group(rows):
    """Keep original order and remove only strictly covered matches."""
    rows=list(dict.fromkeys(rows))
    suffix={v for t,v in rows if t==S}
    nets={ipaddress.ip_network(v) for t,v in rows if t in (I,V)}
    for t,v in rows:
        if t in (D,S):
            parts=v.split('.')
            if any('.'.join(parts[i:]) in suffix for i in range(int(t==S),len(parts))):
                continue
        else:
            n=ipaddress.ip_network(v)
            if any(n.supernet(new_prefix=i) in nets for i in range(n.prefixlen)):
                continue
        yield t,v

def annotate(services,info,records,order,groups,overlaps):
    roles=read('profiles/roles.json')
    need(roles.keys()<=services.keys(),'unknown role')
    evidence=read('overrides/evidence.json')
    for rank,k in enumerate(order):
        source=info[k]['source']
        links=[url for url in evidence.get(source,[]) if url.startswith('https://')]
        level='reference' if links else 'local' if source=='@lan' else 'snapshot'
        scope='exact' if all(t==D for t,_ in services[k]) else 'network' if any(t in (I,V) for t,_ in services[k]) else 'suffix'

        role=roles.get(k,dict(role='服务',related=[]))
        need(set(role['related'])<=services.keys()-{k},k)
        info[k]['profile']=dict(**role,priority=rank,parents=[],before=[],types={},sources={},
                                evidence=level,scope=scope,referenceCount=len(links),
                                business='unverified',device='unverified')
    for g,members in groups.items():
        for k in members:info[k]['profile']['parents'].append(g)
    for k,v,j,parent in overlaps:
        info[k]['profile']['before'].append([j,v,parent])
    for r in records:
        a=info[r['owner']]['profile']
        t=r['type']
        a['types'][t]=a['types'].get(t,0)+1
        a['sources'][r['source']]=r['version']

def compile_all(sha,incremental=False):
    need(re.fullmatch('[a-f0-9]{40}',sha),sha)
    services,info,records,overlaps=load()
    need(overlaps==read('profiles/overlaps.json'),'Unreviewed intersections '+str(overlaps))
    order=read('profiles/order.json')
    need(set(order)==services.keys() and len(set(order))==len(order),'order')
    for a,_,b,_ in overlaps: need(order.index(a)<order.index(b),(a,b))
    groups=read('profiles/groups.json')
    proofs=read('overrides/portal-proofs.json')
    need(set(proofs)=={k for g,ids in groups.items() if g.endswith('-portals') for k in ids},'portal inventory')
    evidence=read('overrides/evidence.json')
    for key,proof in proofs.items():
        validate_portal(key,services[key],proof,evidence[info[key]['source']])
        info[key]['portalProof']=proof
    catalog=dict(services)
    labels=read('profiles/labels.json')
    for k,members in groups.items():
        need(k not in services and re.fullmatch('[a-z0-9-]+',k) and members and len(set(members))==len(members),k)
        rows=[r for m in members for r in services[m]]
        catalog[k]=list(reduce_group(rows))
        info[k]=dict(members=members,aliases=[labels[k]])
    annotate(services,info,records,order,groups,overlaps)
    if out.exists() and not incremental:shutil.rmtree(out)
    out.mkdir(exist_ok=True)
    files={}
    def write(p,s,**meta):
        dest=out/p;dest.parent.mkdir(exist_ok=True,parents=True)
        if not incremental or not dest.exists() or dest.read_bytes()!=s.encode():
            dest.write_bytes(s.encode())
        files[p]=dict(bytes=len(s.encode()),sha256=digest(s.encode()),**meta)
    previous={}
    if incremental and (out/'manifest.json').exists():
        try:
            old=read(out/'manifest.json')
            for path,meta in old['files'].items():
                if 'id' in meta:previous.setdefault(meta['id'],{})[path]=meta
        except (KeyError,TypeError,ValueError):
            previous={}
    compiler=digest(P(__file__).read_bytes())
    reused=0
    for k,rows in catalog.items():
        need(rows and len(set(rows))==len(rows),k)
        info[k]['count']=len(rows)
        key=digest((compiler+json.dumps(rows)).encode())
        info[k]['renderKey']=key
        if k in previous and old.get('services',{}).get(k,{}).get('renderKey')==key:
            saved=previous[k]
            fingerprint=digest(json.dumps(saved,sort_keys=True).encode())
            if (fingerprint==old['services'][k].get('outputKey') and
                all(re.fullmatch(r'[A-Za-z0-9_-]+/[a-z0-9-]+/'+re.escape(k)+r'\.(list|yaml)',p)
                    and (out/p).is_file() and digest((out/p).read_bytes())==d['sha256']
                    for p,d in saved.items())):
                files.update(saved)
                info[k]['outputKey']=fingerprint
                reused+=1
                continue
        rendered={}
        for c,f,part,data in formats(rows):
            path=f'{c}/{f}/{k}.'+('yaml' if c in ('Stash','mihomo') else 'list')
            write(path,data,id=k,client=c,format=f,count=len(part))
            rendered[path]=files[path]
        info[k]['outputKey']=digest(json.dumps(rendered,sort_keys=True).encode())
    if incremental:print('verified render cache hits',reused)
    for p in ('LICENSE','sources/LICENSE.v2fly','sources/lock.json','overrides/evidence.json'):
        write(p,P(p).read_text())
    if network_sources():
        for p in [P('sources/network-lock.json'), *sorted(P('sources/network-data').iterdir())]:
            write(str(p),p.read_text())
    if P('sources/region-classification.json').exists():
        write('sources/region-classification.json',P('sources/region-classification.json').read_text())
    write('provenance.json',json.dumps(records,ensure_ascii=False,indent=1)+'\n')
    if __package__:
        from .ai_index import make_index
    else:
        from ai_index import make_index
    version=P('VERSION').read_text().strip()
    index=make_index(version,info,catalog,files,read("overrides/evidence.json"),read("sources/lock.json"),read("profiles/discovery.json"))
    # Keep large optional filters out of core priority, provenance, and reverse index.
    sys.path.insert(0,str(P.cwd()))
    from build import bulk
    bulk.add(info,catalog,write,files,formats,services)
    bulk.ai_entry(info,files,index)
    from build import native
    native.add(info,write,files,index,services)
    from build import compat
    compat.add(info,write,files,index,out)
    from build import region_fallback
    region_fallback.add(info,write,index,services,formats,files,out)
    from build import policy_overlay
    policy_overlay.add(info,write,index,formats,files,out)
    from build import names
    from build import retire
    retirement=retire.load()
    regional_retirement=retire.load_regional()
    short_paths=names.build(info,files,index,out,write,retirement.get('paths'))
    if retirement:
        retire.verify_targets(retirement,files,short_paths)
        write(retire.REGISTRY,P(retire.REGISTRY).read_text())
    if regional_retirement:
        retire.verify_targets(regional_retirement,files,short_paths)
        need(not info.keys() & retire.REGIONAL_IDS.keys(),'retired regional ID remains live')
        retire.verify_regional_coverage(regional_retirement,files,out)
    from build.selection import enrich
    enrich(index,info,files)
    for path,data in index.items():
        write(path,json.dumps(data,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n')
    if incremental:
        for f in out.rglob('*'):
            if f.is_file() and f.relative_to(out).as_posix() not in files and f.name!='manifest.json':
                f.unlink()
    manifest=dict(schema=3,version=version,source=sha,generated=datetime.datetime.now(datetime.timezone.utc).isoformat(),services=info,shortPaths=short_paths,files=files)
    if retirement:
        manifest['retiredPaths']=retirement['paths']
        manifest['retirementBaseline']=retirement['priorManifestSha256']
    if regional_retirement:
        manifest.setdefault('retiredPaths',{}).update(regional_retirement['paths'])
        manifest['regionalRetirementBaseline']=regional_retirement['priorManifestSha256']
    (out/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,sort_keys=True,indent=1)+'\n')
    print(len(services),'services',len(records),'rules',len(groups),'groups',len(files),'files',len(overlaps),'reviewed overlaps')
if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('sha',nargs='?')
    parser.add_argument('--incremental',action='store_true')
    args=parser.parse_args()
    compile_all(args.sha or subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),args.incremental)
