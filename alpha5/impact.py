"""Fourth batch. Compare direct and hypothetical union membership, never emit rules."""
import csv,io,json,sys,zipfile
from pathlib import Path
from .trace import b,TRIAL,trace

def closure(m,k):
    ids={k}
    while True:
        more={g for g,v in m.items() if ids.intersection(v.get('members',[]))}
        if more<=ids:return ids
        ids.update(more)

def run(root,path,out):
    b.run(root,path,Path(__file__).with_name('fourth.txt'),out)
    m=b.replay(root)[0]
    order=json.loads(Path('profiles/order.json').read_bytes())
    samples=b.read_tables(path.read_bytes())[2]
    with zipfile.ZipFile(path) as z:
        rows=list(csv.DictReader(io.StringIO(z.read('09-第三批独立回查.csv').decode('utf-8-sig'))))
    domain='meta.sr.ht'
    controls={'sub.'+domain,'not'+domain,domain+'.invalid','username.srht.site','sr.ht'}
    hosts={r['输入'] for r in rows+samples}|controls
    idx=b.index(root,m,{t for h in hosts for t in b.tails(h)})
    b.check(len(rows)==60 and len({(r['客户端'],r['输入']) for r in rows})==60,'09 roster')
    results=[]
    for r in rows:
        c,h,k=r['客户端'],r['输入'],r['目标ID']
        first=[]
        for name,trial in [('正式',{}),('假设',TRIAL)]:
            t=trace(idx,c,h,order,trial)
            hits=sorted(t['ranked']+t['outside'])
            first.append(t['first'])
            b.check((str(k in hits),'|'.join(hits),t['first'] or '无参考顺序命中')==
                tuple(r[name+x] for x in ['单集','全库可比集合','参考首命中']),r)
        b.check((first[0]!=first[1])==(r['首命中改变']=='是')==(h in TRIAL),r)
        results.append([c,h,*first])
    ids=closure(m['services'],'sourcehut')
    b.check(ids=={'sourcehut','devtools','global-reviewed-expanded'},ids)
    report=[]
    for c in sorted(b.CLIENTS):
        for h in sorted(hosts):
            before=trace(idx,c,h,order)
            after=trace(idx,c,h,order,{domain:'sourcehut'})
            hits=set(before['ranked']+before['outside'])
            delta=ids-hits if h==domain else set()
            b.check((before!=after)==(h==domain),h)
            report.append(dict(**before,directFirst=after['first'],unionAdded=sorted(delta)))
    b.check(sum(x['first']!=x['directFirst'] for x in report)==5,'trial')
    data=dict(regression=results,controls=sorted(controls),trace=report)
    (out/'impact.json').write_text(json.dumps(data,indent=2))
    print(len(report),len(results),sum(a!=z for _,_,a,z in results))
if __name__=='__main__':run(*map(Path,sys.argv[1:]))
