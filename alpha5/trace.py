"""Offline domain ordering only. Exact additions do not propagate to bundles."""
import json,re,sys
from pathlib import Path
from . import batch as b

TRIAL={'mail.google.com':'gmail','gmail.googleapis.com':'gmail',
       'api.mch.weixin.qq.com':'wechatpay','api2.mch.weixin.qq.com':'wechatpay'}

def trace(idx,client,host,order,trial=None):
    h=host.lower().removesuffix('.')
    b.check(client in b.CLIENTS and len(h)<=253 and all(
        re.fullmatch('[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?',s) for s in h.split('.')),host)
    b.check(len(order)==len(set(order)),'duplicate subscriptions')
    hits=b.match(idx,client,h,False)
    if trial and h in trial:
        hits.add(trial[h])
    ranked=[k for k in order if k in hits]
    return dict(host=h,client=client,first=next(iter(ranked),None),ranked=ranked,
                outside=sorted(hits.difference(order)),policy='unknown')

def run(root,archive,out):
    b.run(root,archive,Path(__file__).with_name('third.txt'),out)
    samples=b.read_tables(archive.read_bytes())[2]
    order=json.loads(Path('profiles/order.json').read_bytes())
    hosts={r['输入'] for r in samples}
    b.check(TRIAL.keys()<=hosts,'missing endpoints')
    idx=b.index(root,b.replay(root)[0],{t for h in hosts for t in b.tails(h)})
    rows=[]
    for c in sorted(b.CLIENTS):
        for h in sorted(hosts):
            before=trace(idx,c,h,order)
            after=trace(idx,c,h,order,TRIAL)
            rows.append(dict(**before,trialFirst=after['first'],trialRanked=after['ranked']))
    (out/'trace.json').write_text(json.dumps(rows,indent=2),encoding='utf8')
    print(len(rows),sum(r['first']!=r['trialFirst'] for r in rows))
if __name__=='__main__':run(*map(Path,sys.argv[1:]))
