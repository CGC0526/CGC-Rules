"""Independent V2Fly GeoSite binary parser for GeoX rule ancestry checks."""
import sys,json,hashlib
from pathlib import Path
# V2Fly routercommon.common.proto: SiteList entry=1, country_code=1, domains=2;
# Domain type=1, string=2, attribute=3; Plain=0, Regex=1, RootDomain=2, Full=3.
def varint(data,pos):
    result=0
    for shift in range(0,70,7):
        if pos>=len(data):raise ValueError('truncated varint')
        value=data[pos];pos+=1;result|=(value&127)<<shift
        if value<128:return result,pos
    raise ValueError('oversize varint')
def fields(raw):
    pos=0;data=memoryview(raw)
    while pos<len(data):
        tag,pos=varint(data,pos);field,wire=tag>>3,tag&7
        if not field:raise ValueError('protobuf field 0')
        if wire==0:v,pos=varint(data,pos)
        elif wire==2:
            n,pos=varint(data,pos)
            if n>len(data)-pos:raise ValueError('truncated byte field')
            v=data[pos:pos+n];pos+=n
        elif wire in (1,5):
            size=8 if wire==1 else 4
            if size>len(data)-pos:raise ValueError('truncated fixed field')
            v=data[pos:pos+size];pos+=size
        else:raise ValueError('unsupported wire type')
        yield field,wire,v
def decode(raw,requested):
    tags=set(x.partition('@')[0].upper() for x in requested)
    output={}
    for f,w,site in fields(raw):
        if f!=1 or w!=2:continue
        items=list(fields(site));name=next((bytes(v).decode('utf-8').upper() for k,w,v in items if k==1 and w==2),None)
        if name not in tags:continue
        if name in output:raise ValueError('duplicate site')
        rows=[]
        for k,w,d in items:
            if k!=2 or w!=2:continue
            t=0;v=None;a=[]
            for k2,w2,x in fields(d):
                if k2==1 and w2==0:t=x
                if k2==2 and w2==2:v=bytes(x).decode('utf-8')
                if k2==3 and w2==2:
                    a.extend(bytes(y).decode('utf-8').casefold() for n,w3,y in fields(x) if n==1 and w3==2)
            if t not in (0,1,2,3) or v is None:raise ValueError('unknown/missing selector')
            rows.append((t,v,a))
        output[name]=rows
    return output
def transform(dataset,name):
    base,sep,attr=name.partition('@')
    rows=dataset[base.upper()]
    if sep:rows=[r for r in rows if attr.casefold() in r[2]]
    # NSZA production conversion groups domain, keyword, full; regex is excluded.
    return [label+','+v for t,label in ((2,'DOMAIN-SUFFIX'),(0,'DOMAIN-KEYWORD'),(3,'DOMAIN')) for tt,v,_ in rows if tt==t]
if __name__=='__main__':
    sys.path.insert(0,str(Path.cwd()))
    from build.compat import load,raw_lines
    lock,projects,snap=load()
    wanted={k:r['path'].split('/')[-1].removesuffix('.conf') for k,r in lock.items() if r['project']=='NSZA156/surge-geox-rules' and '/geosite/' in '/'+r['path']}
    raw=Path(sys.argv[1]).read_bytes();dataset=decode(raw,wanted.values())
    output={}
    for k,name in wanted.items():
        if k in snap:old=raw_lines(snap[k])
        else:
            old=raw_lines((Path('dist')/lock[k]['reusePath']).read_bytes())
        if name.partition('@')[0].upper() not in dataset:
            output[k]=dict(name=name,status='missing');continue
        new=transform(dataset,name)
        output[k]=dict(name=name,status='exact' if old==new else 'same-set' if set(old)==set(new) else 'delta',sourceCount=len(new),baselineCount=len(old),added=len(set(new)-set(old)),removed=len(set(old)-set(new)),selectorSha256=hashlib.sha256(('\n'.join(new)+'\n').encode()).hexdigest())
    print(json.dumps(output,indent=2))

def verify_locked(lock,snap,out,write=None):
    from build.compat import parse,semantic,digest
    import gzip
    base=Path('sources/compat')
    m=json.loads((base/'geox-primary.json').read_text())
    data=(base/'geox-selection.json.gz').read_bytes()
    if digest(data)!=m['geosite']['extractSha256']:raise ValueError('GeoSite selected source digest')
    ds=json.loads(gzip.decompress(data))
    for k,r in m['geosite']['comparison'].items():
        expected=transform(ds,r['name'])
        b=snap[k] if k in snap else (out/lock[k]['reusePath']).read_bytes()
        _,raw=parse(b,lock[k]['ruleType'])
        _,direct=parse(('\n'.join(expected)+'\n').encode(),'RULE-SET')
        if semantic(raw)!=semantic(direct):raise ValueError('GeoSite direct source delta: '+k)
    for k,r in m['geoip']['entries'].items():
        if digest(snap[k])!=r['sha256']:raise ValueError('GeoIP direct source delta: '+k)
    if write:
        write('sources/compat/geox-primary.json',(base/'geox-primary.json').read_text())
        # Publish readable selected primary source for source availability without opaque data.
        write('sources/compat/geox-selection.json',json.dumps(ds,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n')
    return m
