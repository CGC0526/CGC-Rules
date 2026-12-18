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
def load():
    lock=read('sources/lock.json')
    for p,h in lock['hashes'].items(): need(digest(P(p).read_bytes())==h,p)
    evidence=read('overrides/evidence.json')
    services={}; info={}; records=[]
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
        for val in values:
            t=D if val.startswith('=') else S
            v=host(val.removeprefix('='))
            if not src.startswith('@'):need(v in items or t==D and 'full:'+v in items,(src,v))
            rows.append((t,v))
        if k in ('lan','telegram'):
            rows.extend(net(x) for x in P('overrides/lan.txt' if k=='lan' else 'sources/telegram.txt').read_text().splitlines())
        for t,v in rows:
            source=('telegram.txt' if k=='telegram' and t in (I,V) else src)
            records.append(dict(owner=k,type=t,value=v,options=[],source=source,version=lock['commit'] if not source.startswith('@') and source!='telegram.txt' else lock['retrieved'],status='reviewed'))
    collisions=[]
    flat=[(k,a) for k,rows in services.items() for a in rows]
    # Suffix lookups only need the ancestors at label boundaries.
    domain_index={}
    networks=[]
    for k,(typ,value) in flat:
        if typ in (I,V):
            networks.append((k,(typ,value)))
            continue
        need((typ,value) not in domain_index,('duplicate',k,typ,value))
        domain_index[typ,value]=k
    for (typ,value),k in domain_index.items():
        labels=value.split('.')
        for offset in range(0 if typ==D else 1,len(labels)):
            parent='.'.join(labels[offset:])
            j=domain_index.get((S,parent))
            if j is not None:
                need(k!=j,('redundant child',k,value,parent))
                collisions.append([k,value,j,parent])
    for (k,a),(j,b) in combinations(networks,2):
        if not (covers(a,b) or covers(b,a)):continue
        need(k!=j and a!=b,(k,j,a,b))
        collisions.append([k,a[1],j,b[1]] if covers(b,a) else [j,b[1],k,a[1]])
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
def compile_all(sha):
    need(re.fullmatch('[a-f0-9]{40}',sha),sha)
    services,info,records,overlaps=load()
    need(overlaps==read('profiles/overlaps.json'),'Unreviewed intersections '+str(overlaps))
    order=read('profiles/order.json')
    need(set(order)==services.keys() and len(set(order))==len(order),'order')
    for a,_,b,_ in overlaps: need(order.index(a)<order.index(b),(a,b))
    groups=read('profiles/groups.json')
    catalog=dict(services)
    labels=read('profiles/labels.json')
    for k,members in groups.items():
        need(k not in services and re.fullmatch('[a-z0-9-]+',k) and members and len(set(members))==len(members),k)
        rows=[r for m in members for r in services[m]]
        catalog[k]=[a for a in rows if not any(covers(b,a) for b in rows if a!=b)]
        info[k]=dict(members=members,aliases=[labels[k]])
    if out.exists():shutil.rmtree(out)
    out.mkdir()
    files={}
    def write(p,s,**meta):
        dest=out/p;dest.parent.mkdir(exist_ok=True,parents=True)
        dest.write_bytes(s.encode())
        files[p]=dict(bytes=len(s.encode()),sha256=digest(s.encode()),**meta)
    for k,rows in catalog.items():
        need(rows and len(set(rows))==len(rows),k)
        info[k]['count']=len(rows)
        for c,f,part,data in formats(rows):
            write(f'{c}/{f}/{k}.'+('yaml' if c in ('Stash','mihomo') else 'list'),data,id=k,client=c,format=f,count=len(part))
    for p in ('LICENSE','sources/LICENSE.v2fly','sources/lock.json','overrides/evidence.json'):
        write(p,P(p).read_text())
    write('provenance.json',json.dumps(records,ensure_ascii=False,indent=1)+'\n')
    manifest=dict(version=P('VERSION').read_text().strip(),source=sha,generated=datetime.datetime.now(datetime.timezone.utc).isoformat(),services=info,files=files)
    (out/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,sort_keys=True,indent=1)+'\n')
    print(len(services),'services',len(records),'rules',len(groups),'groups',len(files),'files',len(overlaps),'reviewed overlaps')
if __name__=='__main__':compile_all(sys.argv[1] if len(sys.argv)>1 else subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip())
