"""Verify B6 intake and the B5R independently rendered subscription/metadata hashes."""
import csv,io,json,re,sys,zipfile
from collections import defaultdict
from pathlib import Path
from . import fifth,delta
from .trace import b,trace
from .impact import closure
from .baseline import reduce_group,formats

def readcsv(z,name):
    return list(csv.DictReader(io.StringIO(z.read(name).decode('utf-8-sig')),strict=True))

def reconstruct_metadata(root,m,extras,compiled,services_after,raw_files=False):
    def read(p):return json.loads((root/p).read_bytes())
    def encode(x,indent=None):
        return (json.dumps(x,ensure_ascii=False,indent=indent,sort_keys=indent is None,
                           separators=(',',':') if indent is None else None)+'\n').encode()
    p=read('provenance.json');e=read('overrides/evidence.json')
    rows=defaultdict(list)
    for x in p:rows[x['owner']].append((x['type'],x['value']))
    catalog=read('ai/catalog.json');domains=read('ai/domains.json')
    details={}
    for k,x in extras.items():
        for item in x:
            h=item['host'];key='@exact-'+k+'-'+h
            b.check(key not in e and h not in domains['matches']['DOMAIN'],h)
            p.append(dict(owner=k,type='DOMAIN',value=h,options=[],source=key,version=item['reviewed'],status='reviewed'))
            e[key]=[item['proof']]
            rows[k].append(('DOMAIN',h))
            domains['matches']['DOMAIN'][h]=k
    code=Path('build/compile.py').read_bytes()
    for k,(old,new) in services_after.items():
        b.check(old==m['services'][k] and [old['count'],new['count']]==compiled['counts'][k],k)
        b.check(all(old.get(field)==new.get(field) for field in set(old)|set(new)
                    if field not in {'count','exactAdditions','profile','outputKey','renderKey'}),k)
        fmt=list(reduce_group([r for s in old['members'] for r in rows[s]])) if 'members' in old else rows[k]
        # Verify render and per-file fingerprints from the actual compiler output.
        b.check(new['renderKey']==b.digest((b.digest(code)+json.dumps(fmt)).encode()),(k,'renderKey'))
        rendered={}
        for c,f,part,body in formats(fmt):
            path=c+'/'+f+'/'+k+('.yaml' if c in ('Stash','mihomo') else '.list')
            rendered[path]=dict(bytes=len(body.encode()),sha256=b.digest(body.encode()),id=k,client=c,format=f,count=len(part))
            b.check(rendered[path]['sha256']==compiled['changes'][path]['after'],path)
        b.check(new['outputKey']==b.digest(json.dumps(rendered,sort_keys=True).encode()),(k,'outputKey'))
        cat=catalog['ids'][k];cat['count']=len(fmt)
        path=cat['detail']
        if path not in details:details[path]=read(path)
        detail=details[path]['ids'][k];detail['count']=len(fmt)
        if k in extras:
            b.check(new.get('exactAdditions')==extras[k],k)
            profile=new['profile']
            oldprofile=dict(old['profile'])
            for item in extras[k]:
                oldprofile['sources']=dict(oldprofile['sources'],**{'@exact-'+k+'-'+item['host']:item['reviewed']})
            oldprofile['types']=dict(oldprofile['types'],DOMAIN=len(extras[k]))
            b.check(oldprofile==profile,(k,'profile diff'))
            detail['source']=profile['sources']
            detail['matches']=fmt
            detail['coverageBoundary'].update(shape='multiple-matches',depthReviewSuggested=False)
            for item in extras[k]:detail['sourceReferences']['@exact-'+k+'-'+item['host']]=[item['proof']]
        else:
            b.check('members' in old and old.get('profile')==new.get('profile'),k)
            detail['coverageBoundary']['depthReviewSuggested']=any(len(rows[x])==1 and not (x in {'httpdns','pcdn','lan','basic','enhanced','privacy','ad-extended','dns-bogus-ip','ads','tracking'} or x.startswith(('ads-','tracking-'))) for x in old['members'])
    files={'provenance.json':encode(p,1),'overrides/evidence.json':encode(e,2),
           'ai/catalog.json':encode(catalog),'ai/domains.json':encode(domains)}
    files.update({n:encode(v) for n,v in details.items()})
    return files if raw_files else {k:b.digest(v) for k,v in files.items()}

def verify_b5r(root,archive,out):
    trial=Path(__file__).with_name('fifth-trial.json')
    trialmap={x['host']:x['id'] for x in json.loads(trial.read_bytes())}
    delta.run(root,trial,out/'b5r-trial')
    compiled=json.loads((out/'b5r-trial/delta.json').read_bytes())
    m=b.replay(root)[0]
    with zipfile.ZipFile(archive) as z:
        a=readcsv(z,'10a-B5R-01-编译差异.csv')
        cases=readcsv(z,'10b-B5R-01-静态回归.csv')
        extras=json.loads(z.read('10g-B5R-01-隔离编译输入.json'))
        services=json.loads(z.read('10i-B5R-01-manifest服务变化.json'))
    b.check({x['host']:k for k,v in extras.items() for x in v}==trialmap,'B5R inputs')
    changes={x['path']:x for x in a if x['class']!='metadata'}
    metadata={x['path']:x for x in a if x['class']=='metadata'}
    b.check(len(a)==63 and len(changes)==54 and len(metadata)==9 and set(changes)==set(compiled['changes']),'B5R paths')
    for path,r in compiled['changes'].items():
        dot=changes[path]
        b.check(dot['class']==('alias' if 'aliasOf' in r else 'canonical') and
            dot['baseline_sha256']==r['before'] and dot['candidate_sha256']==r['after'],path)
    b.check(set(services)==set(compiled['counts']),'service changes')
    hashes=reconstruct_metadata(root,m,extras,compiled,services)
    b.check(set(metadata)==set(hashes)|{'manifest.json'},'metadata scope')
    for path,sha in hashes.items():
        b.check(metadata[path]['baseline_sha256']==m['files'][path]['sha256'] and
                metadata[path]['candidate_sha256']==sha,(path,'metadata digest'))
    # DOT's full rebuild uses a new generated time, so its manifest SHA need not equal Fixed.
    b.check(metadata['manifest.json']['added']=='top-level differences files,generated,services'
        and metadata['manifest.json']['baseline_sha256']!=metadata['manifest.json']['candidate_sha256'],'manifest scope')
    order=json.loads(Path('profiles/order.json').read_bytes())
    idx=b.index(root,m,{t for r in cases for t in b.tails(r['host'])})
    seen=defaultdict(set)
    for r in cases:
        c,h,k=r['client'],r['host'],r['id']
        t=trace(idx,c,h,order)
        before=set(t['ranked']+t['outside'])
        after=before|closure(m['services'],trialmap[h]) if h in trialmap else before
        first=next((k for k in order if k in after),'none')
        b.check((str(k in before),str(k in after),'|'.join(sorted(before)),'|'.join(sorted(after)),t['first'] or 'none',first)==
            tuple(r[x] for x in ('before_standalone','after_standalone','before_full','after_full','before_ref_first','after_ref_first')),(k,c,h))
        b.check(r['device']=='unknown' and c not in seen[k,h,r['class']],(k,c,h))
        seen[k,h,r['class']].add(c)
    b.check(len(cases)==260 and all(x==b.CLIENTS for x in seen.values()),'B5R samples')
    report=dict(subscriptionHashes=len(changes),metadataHashes=hashes,manifest='scope checked; generated timestamp not replayed',
                cases=len(cases),publish=False)
    (out/'b5r.json').write_text(json.dumps(report,indent=2)+'\n')
    print('B5R',len(changes),len(hashes),len(cases))

def run(root,archive,compare,out):
    fifth.run(root,archive,compare,out,'sixth',22)
    verify_b5r(root,archive,out)
if __name__=='__main__':run(*map(Path,sys.argv[1:]))
