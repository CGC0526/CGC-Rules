"""E18 strict exact-host routing delta; no private profile or network connection."""
import argparse,hashlib,json,pathlib,sys
from collections import Counter
P=pathlib.Path
AP=argparse.ArgumentParser();AP.add_argument('--baseline',type=P,required=True);AP.add_argument('--candidate',type=P,required=True);AP.add_argument('--out',type=P,required=True)
A=AP.parse_args()
H=lambda b:hashlib.sha256(b).hexdigest()
reg=json.loads(P('overrides/e18-direct-exact.json').read_text())
hosts=[x['host'] for x in reg['entries']]
assert hosts==['support-cn.samsung.com.cn','www.acer.com.cn','www.ikea.cn','consumer.panasonic.cn'] and len(set(hosts))==4
assert all(x['type']=='DOMAIN' and x['policy']=='DIRECT' for x in reg['entries']) and reg['before']=='global-plus'
order=['media-cn-expanded','tencent-meeting-cn','government-cn','samsclub-cn','yonghui','teld','global-plus','mainland-regional','overseas-regional']
policy={'media-cn-expanded':'Local Media','tencent-meeting-cn':'DIRECT','government-cn':'DIRECT','samsclub-cn':'DIRECT','yonghui':'DIRECT','teld':'DIRECT','global-plus':'Proxy','mainland-regional':'DIRECT','overseas-regional':'Proxy',reg['id']:'DIRECT'}
neworder=order[:order.index('global-plus')]+[reg['id']]+order[order.index('global-plus'):]
tmraw=(A.baseline/'TEST-MANIFEST.json').read_bytes();assert H(tmraw)=='3ccad9ef72ae2c5e896675ebf7dfb3786ee54f313bbf5dc5537dfa49eaf0fe76'
tm=json.loads(tmraw);m=json.loads((A.candidate/'manifest.json').read_bytes());old=tm['files']
assert len(old)==189 and len(set(x['path'] for x in old))==189
for e in old:
    p=e['path'];assert len((A.baseline/p).read_bytes())==e['size'] and H((A.baseline/p).read_bytes())==e['sha256']
    assert (A.candidate/p).read_bytes()==(A.baseline/p).read_bytes(),('existing subscription modified',p)
assert reg['id'] not in [k for ks in json.loads(P('profiles/groups.json').read_text()).values() for k in ks]
def decode(path,raw):
    client,fmt,_=path.split('/')
    lines=raw.decode().splitlines()
    if client in ['Stash','mihomo']:
        assert lines.pop(0)=='payload:'
        lines=[json.loads(l[4:]) for l in lines]
    out=[]
    for l in lines:
        if fmt=='domain':
            pre='+.' if client in ['Stash','mihomo'] else '.'
            t,x=('DOMAIN-SUFFIX',l[len(pre):]) if l.startswith(pre) else ('DOMAIN',l)
        else:t,x=l.split(',')
        assert t in ('DOMAIN-SUFFIX','DOMAIN')
        out.append((t,x))
    assert len(out)==len(set(out))
    return out
def path(c,f,n):return c+'/'+f+'/'+n+('.yaml' if c in ['Stash','mihomo'] else '.list')
def hit(rows,h):
    if ('DOMAIN',h) in rows:return True
    labs=h.split('.');return any(('DOMAIN-SUFFIX','.'.join(labs[i:])) in rows for i in range(len(labs)))
def pick(names,sets,h):return next((n for n in names if hit(sets[n],h)),None)
forms={'Surge':['combined','domain','non-ip'],'Loon':['combined'],'Shadowrocket':['combined'],'Stash':['classical','domain'],'mihomo':['classical','domain']}
results=[];precedence=[];counts={}
for c,formats in forms.items():
    for f in formats:
        p=path(c,f,reg['id']);b=(A.candidate/p).read_bytes();rows=decode(p,b);assert rows==[('DOMAIN',h) for h in hosts],p
        d=m['files'][p];assert d['count']==4 and d['sha256']==H(b)
        results.append({'path':p,'sha256':H(b),'size':len(b),'count':len(rows),'pass':True})
    f=formats[0]
    sets={n:set(decode(path(c,f,n),(A.candidate/path(c,f,n)).read_bytes())) for n in neworder}
    probes=set()
    for n in order:
        for t,h in sets[n]:
            probes.update((h,'sub.'+h,'fake'+h,h+'.invalid'))
    probes.update(['www.baidu.com','www.google.com','www.gov.cn','chatgpt.com','www.youtube.com','www.alipay.com','weixin.qq.com','www.ikea.com','www.acer.com','www.samsung.com','www.panasonic.com','voovmeeting.com','example.invalid'])
    probes.update(hosts)
    for h in hosts:probes.update(('sub.'+h,'fake'+h,h+'.invalid','.'.join(h.split('.')[1:])))
    changed=Counter()
    for h in sorted(probes):
        orig=pick(order,sets,h);rev=pick(neworder,sets,h)
        if h in hosts:
            assert orig=='global-plus' and rev==reg['id'],(c,h,orig,rev)
            changed[h]+=1
            precedence.append({'client':c,'host':h,'before':orig,'before_policy':policy[orig],'after':rev,'after_policy':policy[rev]})
        else:assert orig==rev,(c,h,orig,rev)
    assert set(changed)==set(hosts)
    counts[c]={'probes':len(probes),'changed_exact_hosts':4,'unchanged':len(probes)-4,'pass':True}
res={'baselineSource':tm['source'],'baselineArtifact':reg['baselineArtifact'],'baselineManifestSha256':H(tmraw),'revisionSource':m['source'],'revisionManifestSha256':H((A.candidate/'manifest.json').read_bytes()),'unchanged_old_artifact_files':len(old),'new_formats':results,'five_client_reference_precedence':precedence,'reference_regression':counts,'ordered_before':order,'ordered_after':neworder,'scope':'static isolated format decoder and ordered reference; no private configuration, no live iOS or external destination used'}
A.out.parent.mkdir(parents=True,exist_ok=True);A.out.write_text(json.dumps(res,indent=2)+'\n');print('E18 ROUTING exact four hosts; 9 formats; 189 pinned artifact files unchanged; reference controls',counts)
