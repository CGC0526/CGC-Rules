"""Offline pilot intake. No network access or promotion of supplied claims."""
import csv, io, json, sys, zipfile
from collections import defaultdict, Counter
from pathlib import Path
from .baseline import PIN, check, digest, replay
from .catalog import PILOT

PR='afc9a6e76ed722ada22a894175263c9afc34f6a4'
CLIENTS={'Surge','Loon','Stash','Shadowrocket','mihomo'}
HEADERS={'01':'ID 名称 4.2条数 正式或候选 功能 主机 匹配类型 归属 证据ID 正例及预期 反例及预期 单集 全库 组合顺序 首命中 平台及版本 设备实测 结论 下一步',
         '03':'证据ID 服务ID 功能 来源URL 作者 版本或查阅日期 原文位置 可验证摘要 许可 能证明的范围 不能证明的范围 复核状态',
         '07':'ID 版本 客户端 输入 单集实际 全库可比域名实际 参考顺序首命中 真实设备'}

def table(z,key):
    names=[p for p in z.infolist() if p.filename.startswith(key+'-') and p.filename.endswith('.csv')]
    check(len(names)==1 and names[0].file_size<8_000_000,key)
    data=csv.reader(io.StringIO(z.read(names[0]).decode('utf-8-sig')),strict=True)
    header=next(data)
    check(header==HEADERS[key].split(),key)
    rows=[]
    for row in data:
        check(len(row)==len(header),key)
        rows.append(dict(zip(header,row)))
    return rows

def index(root,m,hosts):
    exact=defaultdict(set)
    suffix=defaultdict(set)
    for p,v in m['files'].items():
        if v.get('format') not in ('combined','classical'):continue
        with (root/p).open(encoding='utf-8-sig') as lines:
            for line in lines:
                parts=line.strip().removeprefix('- ').strip('"').split(',')
                if len(parts)!=2:continue
                t,h=parts
                if h not in hosts:continue
                if t=='DOMAIN':exact[v['client'],h].add(v['id'])
                if t=='DOMAIN-SUFFIX':suffix[v['client'],h].add(v['id'])
    return exact,suffix

def tails(host):
    labels=host.removeprefix('*.').split('.')
    return ['.'.join(labels[i:]) for i in range(len(labels))]

def match(idx,client,host,candidate):
    exact,suffix=idx
    hits=set(exact.get((client,host),())) if not host.startswith('*.') else set()
    for tail in tails(host):hits.update(suffix.get((client,tail),()))
    if candidate and host in {'account.apple.com','gsa.apple.com'}:
        hits.add('apple-account')
    return hits

def audit(root,package,out):
    check(root.resolve() not in out.resolve().parents,'output inside Fixed')
    order=json.loads(Path('profiles/order.json').read_bytes())
    check(digest(json.dumps(order).encode())=='21d50c4b92ae7dbc6cfee789ac472e31c6ee2779f616a431349f609037cfcd42','order drift')
    m=replay(root)[0]
    raw=package.read_bytes()
    fingerprint=digest(raw)
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        rows,refs,samples=[table(z,k) for k in HEADERS]
    check((len(rows),len(refs),len(samples))==(405,27,215),'pilot inventory')
    byid={}
    for r in refs:
        key=r['证据ID']
        check(key and key not in byid and r['服务ID'] in PILOT and r['来源URL'].startswith('https://'),key)
        byid[key]=r['服务ID']
    hosts={t for r in rows+samples for t in tails(r.get('输入',r.get('主机')))}
    idx=index(root,m,hosts)
    distinct=set()
    stats=Counter()
    for r in rows+samples:
        sample='输入' in r
        k=r['ID']
        version=r['版本'] if sample else r['正式或候选']
        candidate=version!='4.2.0'
        if candidate:check(k=='apple-account' and version==('#49' if sample else '#49 candidate '+PR[:8]),version)
        c=r['客户端'] if sample else r['平台及版本'].split()[0]
        h=r['输入'] if sample else r['主机']
        check(k in PILOT and c in CLIENTS and r.get('真实设备',r.get('设备实测'))=='unknown',k)
        if not sample:
            check(all(byid.get(i)==k for i in r['证据ID'].split(';')),r['证据ID'])
            check(int(r['4.2条数'])==m['services'][k]['count'],k)
        key=(sample,k,version,h,r.get('功能'),c)
        check(key not in distinct,key)
        distinct.add(key)
        if h=='unknown':
            check(not sample and r['单集']==r['首命中']=='unknown',key)
            stats['unknown']+=1
            continue
        hits=match(idx,c,h,candidate)
        first=next((i for i in order if i in hits),None)
        names='|'.join(sorted(hits))
        if sample:
            expected=(str(k in hits),names,first or '无参考顺序命中')
            observed=tuple(r[x] for x in ('单集实际','全库可比域名实际','参考顺序首命中'))
        else:
            expected=('covered' if k in hits else 'not-covered','可比域名选择器 covered: '+names if hits else 'none-in-comparable-domain-rules',first or '参考 order 中无命中；非 FINAL/策略结论')
            observed=tuple(r[x] for x in ('单集','全库','首命中'))
        check(observed==expected,(key,observed,expected))
        stats[('sample' if sample else 'claim')+('_candidate' if candidate else '_release')]+=1
    check(all(sum(key[:-1]==p for key in distinct)==5 for p in {x[:-1] for x in distinct}),'missing client')
    check(stats==Counter(claim_release=340,claim_candidate=20,sample_release=165,sample_candidate=50,unknown=45),'version totals')
    check(fingerprint=='4723cb3bf8c9f0c97ffde278a289e752426a4ec165e459d8d0cedc4105518c4e','unreviewed pilot archive')
    out.mkdir(parents=True)
    for name,data in [('sources',refs),('published',[x for x in rows if x['正式或候选']=='4.2.0']),
                      ('candidate49',[x for x in rows if x['正式或候选']!='4.2.0']),('samples',samples)]:
        (out/(name+'.json')).write_text(json.dumps(dict(manifest=PIN,package=fingerprint,
            candidateCommit=PR if name in ('candidate49','samples') else None,
            review='static-only',device='unknown',sourceContent='unverified',records=data),ensure_ascii=False,indent=1),encoding='utf8')
    print(stats)
if __name__=='__main__':audit(*map(Path,sys.argv[1:]))
