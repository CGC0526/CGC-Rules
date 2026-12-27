"""Read-only intake for Fixed single-selector batches. Outputs are advisory."""
import csv, io, json, sys, zipfile
from collections import defaultdict
from pathlib import Path, PurePosixPath
from .baseline import PIN, check, digest, replay
from .evidence import CLIENTS, HEADERS, match, index, tails
FIXED='b2abe38d65c79947e215747bff21b951acb7486c'
EXTRA='样本类型 单集预期 推荐格式路径 推荐格式实际 参考顺序 可比范围 结果'
def read_tables(raw):
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        names=z.namelist()
        check(len(set(names))==len(names)<=32 and sum(x.file_size for x in z.infolist())<32000000,'zip inventory')
        paths={i.filename for i in z.infolist() if not i.is_dir()}
        check(all(not PurePosixPath(p).is_absolute() and '..' not in PurePosixPath(p).parts and
                  str(PurePosixPath(p))==p and '\\' not in p for p in paths),'zip paths')
        sums={}
        for line in z.read('SHA256SUMS.txt').decode('utf-8-sig').splitlines():
            sha,name=line.split('  ',1)
            name=name.removeprefix('./')
            check(name not in sums and digest(z.read(name))==sha,name)
            sums[name]=sha
        check(set(sums)==paths-{'SHA256SUMS.txt'},'unregistered files')
        tables=[]
        for code,fields in HEADERS.items():
            names=[p for p in z.namelist() if p.startswith(code+'-') and p.endswith('.csv')]
            check(len(names)==1 and names[0] in sums,code)
            data=csv.DictReader(io.StringIO(z.read(names[0]).decode('utf-8-sig')),strict=True)
            check(data.fieldnames==(fields+(' '+EXTRA if code=='07' else '')).split(),code)
            rows=list(data)
            check(rows and all(None not in r and None not in r.values() for r in rows),code)
            tables.append(rows)
        return tables

def decode(root,p):
    lines=(root/p).read_text(encoding='utf8').splitlines()
    if p.endswith('.yaml'):
        check(lines[0]=='payload:' and len(lines)==2 and lines[1].startswith('  - '),p)
        lines=[json.loads(lines[1][4:])]
    check(len(lines)==1,p)
    value=lines[0]
    if '/domain/' in p:
        prefix='+.' if p.endswith('.yaml') else '.'
        return ('DOMAIN-SUFFIX',value[len(prefix):]) if value.startswith(prefix) else ('DOMAIN',value)
    t,h=value.split(',')
    check(t in {'DOMAIN','DOMAIN-SUFFIX'},p)
    return t,h

def validate(root,m,order,expected,tables):
    cards,refs,samples=tables
    byid={}
    for r in refs:
        i=r['证据ID']
        check(i and i not in byid and r['服务ID'] in expected and r['来源URL'].startswith('https://'),i)
        byid[i]=r['服务ID']
    rows={r['owner']:(r['type'],r['value']) for r in json.loads((root/'provenance.json').read_bytes())}
    rec={}
    for k in expected:
        service=m['services'][k]
        check(service['count']==1 and k in rows,k)
        for c in CLIENTS:
            fmt=service['recommended'][c]
            p=f'{c}/{fmt}/{k}.'+('yaml' if c in ('Stash','mihomo') else 'list')
            check(m['files'][p]['id']==k and decode(root,p)==rows[k],p)
            rec[k,c]=p
    hosts={t for r in samples+cards for t in tails(r.get('输入',r.get('主机')))}
    idx=index(root,m,hosts)
    seen=defaultdict(set)
    links=set()
    for r in cards+samples:
        k=r['ID']
        sample='输入' in r
        c=r['客户端'] if sample else r['平台及版本'].split()[0]
        h=r['输入'] if sample else r['主机']
        check(k in expected and c in CLIENTS and h and '*' not in h and h==h.lower(),(k,c,h))
        hits=match(idx,c,h,False)
        names='|'.join(sorted(hits))
        first=next((x for x in order if x in hits),'无参考顺序命中')
        t,value=rows[k]
        hit=h==value or (t=='DOMAIN-SUFFIX' and h.endswith('.'+value))
        check(hit==(k in hits),(k,c,h))
        if sample:
            key=('sample',k,h,r['样本类型'])
            check(r['版本']=='4.2.0 Fixed '+FIXED and r['真实设备']=='unknown',key)
            check(r['推荐格式路径']==rec[k,c] and r['单集实际']==r['单集预期']==r['推荐格式实际']==str(hit),key)
            check(r['全库可比域名实际']==names and r['参考顺序首命中']==first,key)
        else:
            key=('card',k,h,r['证据ID'],r['功能'])
            check(r['正式或候选']=='4.2.0' and r['4.2条数']=='1' and r['设备实测']=='unknown',key)
            check(h==value and r['全库']=='covered: '+names and r['首命中']==first and r['单集'].split('（')[0]=='covered',key)
            for i in r['证据ID'].split(';'):
                check(byid.get(i)==k,i)
                links.add(i)
        check(c not in seen[key],key)
        seen[key].add(c)
    check(links==set(byid) and all(cs==CLIENTS for cs in seen.values()),'missing evidence or client')
    result={}
    for k in sorted(expected):
        t,h=rows[k]
        cases=[r for r in samples if r['ID']==k]
        check(any(r['ID']==k for r in cards) and {x['单集实际'] for x in cases}=={'True','False'},k)
        check({h,'sub.'+h,h+'.invalid'}<={r['输入'] for r in cases},k)
        result[k]=dict(selector=[t,h],source='linked-unverified',business='unknown',
            standalone='static-samples-pass',ordered='reference-only',freshness='unknown',
            clients='five-static-formats',device='unknown',samples=len(cases),
            comparableMatches={c:sorted(match(idx,c,h,False)) for c in sorted(CLIENTS)})
    return result

def run(root,archive,roster,out):
    check(root.resolve() not in out.resolve().parents,'inside release')
    raw=archive.read_bytes()
    ids=roster.read_text().splitlines()
    check(ids and len(ids)==len(set(ids)),'invalid roster')
    order=json.loads(Path('profiles/order.json').read_bytes())
    check(digest(json.dumps(order).encode())=='21d50c4b92ae7dbc6cfee789ac472e31c6ee2779f616a431349f609037cfcd42','order')
    tables=read_tables(raw)
    if set(ids)==set(Path(__file__).with_name('second.txt').read_text().splitlines()):
        check(digest(raw)=='7eaeba23165ce1b24b7434613829d16cdac241ff5bb6397371aa439de7ad535e','second batch changed')
    if set(ids)==set(Path(__file__).with_name('third.txt').read_text().splitlines()):
        check(digest(raw)=='6ffa16644fb594e0b57ec51884a5d172b96f9db96453a7447e19a8aa206435e0','third batch changed')
    if set(ids)==set(Path(__file__).with_name('fourth.txt').read_text().splitlines()):
        check(digest(raw)=='087f338eabc39f69bd2f903990ca46e20c334ce5f32aaa8406382678dfc19822','fourth batch changed')
    if set(ids)==set(Path(__file__).with_name('fifth.txt').read_text().splitlines()):
        check(digest(raw)=='1ca8d089c336fd0dba1e9068124ec2087518cdb71bce3b668b330212f286d173','fifth batch changed')
    if set(ids)==set(Path(__file__).with_name('sixth.txt').read_text().splitlines()):
        check(digest(raw)=='3e17c7c051f90cb23f7c0e10e6453fb76e45296207300447de288c75c80ead21','sixth batch changed')
    if set(ids)==set(Path(__file__).with_name('seventh.txt').read_text().splitlines()):
        check(digest(raw)=='dbf08f1c6ff89ddcbfcb755fc47d1eac4c16c645e6e4a27ec4f88f91f33429c3','seventh batch changed')
    report=validate(root,replay(root)[0],order,set(ids),tables)
    data=dict(manifest=PIN,archive=digest(raw),counts=list(map(len,tables)),services=report)
    out.mkdir(parents=True)
    (out/'audit.json').write_text(json.dumps(data,indent=2,ensure_ascii=False),encoding='utf8')
    print(data['counts'],len(report))
if __name__=='__main__':run(*map(Path,sys.argv[1:]))
