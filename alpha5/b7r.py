"""Audit DOT's regional evidence roster against independent Fixed replay and trial."""
import csv,io,json,sys,zipfile
from collections import Counter,defaultdict
from pathlib import Path
from .baseline import check,digest,replay
from . import gap_audit,regional_trial
from build.coverage_map import CLIENTS,Index,decode_combined

def run(root,b7r,b7,out):
    raw=b7r.read_bytes()
    check(digest(raw)=='fdeb989439dd9af277003ddad5bca0de5bc7e1e2d79476cfec9d29ce201bee19','B7R archive')
    out.mkdir(parents=True)
    gap_audit.run(root,out/'gaps')
    regional_trial.run(root,b7,out/'trial')
    actual=json.loads((out/'trial/regional-trial.json').read_bytes())
    gaps=json.loads((out/'gaps/gap-audit.json').read_bytes())
    m=replay(root)[0]
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        registered={}
        check(z.testzip() is None and len(z.namelist())==len(set(z.namelist())),'zip integrity')
        for l in z.read('SHA256SUMS.txt').decode('utf-8-sig').splitlines():
            sha,n=l.split('  ',1);n=n.removeprefix('./')
            check(n not in registered and digest(z.read(n))==sha,n);registered[n]=sha
        check(set(registered)=={p.filename for p in z.infolist() if not p.is_dir()}-{'SHA256SUMS.txt'},'zip inventory')
        def csvread(n):return list(csv.DictReader(io.StringIO(z.read(n).decode('utf-8-sig')),strict=True))
        def read(n):return json.loads(z.read(n))
        rows=csvread('02-既有108项审查.csv');fresh=csvread('01-12个新地域候选.csv')
        stats=read('02a-108项统计.json')
        lines=csvread('02b-原差额精确复核候选.csv');tests=csvread('03a-五端精确边界样本.csv')
        dot=read('03-区域补强建议与五端回归.json');renders=read('03b-原格式渲染模拟摘要.json')
    source={(r['type'],r['host']):r for r in gaps['records']}
    keys={(r['原类型'],r['匹配值']):r for r in rows}
    check(len(rows)==len(keys)==108 and set(keys)==set(source),'108 inventory')
    for key,r in keys.items():
        x=source[key]
        check(set(r['正式服务ID'].split('|'))==set(x['owners']) and r['原大陆可比']==r['原海外可比']=='absent'
              and r['.cn']==str(x['cnLabel']) and r['实际设备']=='unknown',key)
    groups=Counter(r['处理分组'] for r in rows)
    check(groups==stats['groups'] and Counter(r['区域业务归属'] for r in rows)==stats['regions'],'classification totals')
    ids={r['证据编号']:r for r in rows}
    check(len(ids)==108 and len(lines)==41 and all(x['证据编号'] in ids and x['旧选择器']==ids[x['证据编号']]['原类型']+','+ids[x['证据编号']]['匹配值'] for x in lines),'conditional candidates')
    prop={r['host']:r for r in actual['proposals']}
    records={r['匹配值']:r for r in fresh}
    check(len(fresh)==len(records)==12 and set(records)==set(prop),'12 inventory')
    for h,r in records.items():
        p=prop[h]
        check(r['类型']=='DOMAIN' and r['服务ID']==p['id'] and p['region']==r['区域业务归属']+'-regional' and r['真实设备']=='unknown',h)
    for x in actual['reports']:
        r=dot['all_clients'][x['client']][x['region']]
        for k,v in [('fixed','fixed'),('b5r','B5R10'),('b6r','B6R12'),('minimalShadow','only_bandcamp_simulation'),('all12Shadow','all_12_simulation')]:
            check(r[v]==x[k],(x['client'],x['region'],k))
    check(renders==actual['renderHashes'],'18 render hashes')
    additions={k:{('DOMAIN',r['host']) for r in prop.values() if r['region']==k} for k in ('mainland-regional','overseas-regional')}
    seen=set()
    for c in CLIENTS:
        yaml=c in ('Stash','mihomo')
        for k in additions:
            p=c+('/classical/' if yaml else '/combined/')+k+('.yaml' if yaml else '.list')
            rows0=set(decode_combined((root/p).read_bytes(),yaml))
            idx=Index();idx.add(0,k,rows0)
            for r in tests:
                if r['client']!=c or r['checked_region']!=k:continue
                h=r['host'];sample=r['sample'];row=('DOMAIN',sample)
                check(r['proposed_region']==prop[h]['region'] and r['device']=='unknown',r)
                before=idx.classify(row)[0]=='covered';after=before or row in additions[k]
                check((str(before),str(after),str(after and not before))==tuple(r[t] for t in ('before','after','new_match')),r)
                key=(c,k,h,r['case'])
                check(key not in seen,key);seen.add(key)
    check(len(tests)==len(seen)==720,'sample count')
    summary=dict(historical=108,groups=groups,conditionalHosts=len(lines),exactCandidates=12,samples=720,
                 regionHashes=18,metrics=50,publish=False,fullCi='not run')
    (out/'b7r-receipt.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
    print(summary)
if __name__=='__main__':run(*map(Path,sys.argv[1:]))
