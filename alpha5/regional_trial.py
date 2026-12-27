"""Reproduce the existing regional test without changing its limits or source locks."""
import json,sys,zipfile
from pathlib import Path
from collections import Counter
from .trace import b,trace
from .baseline import formats
from .impact import closure
from build.coverage_map import CLIENTS,Index,decode_combined,compare

LIMITS={'mainland-regional':('mainland-plus',4),
        'overseas-regional':('global-plus',118)}
BASES={'le':'le.com','bandcamp':'bandcamp.com','cern':'cern.ch','snapcraft':'snapcraft.io'}
REGIONS={'le':'mainland-regional','bandcamp':'overseas-regional',
         'cern':'overseas-regional','snapcraft':'overseas-regional'}

def counts(target, selected):
    a=Counter(x[1] for x in compare(target,[('region',selected)]))
    return dict(targetRows=len(target),**{k:a[k] for k in ('covered','partial','absent')})

def run(root,archive,out):
    m=b.replay(root)[0]
    with zipfile.ZipFile(archive) as z:
        extras=json.loads(z.read('10-build-input/candidate/overrides/exact-additions.json'))
        actual=json.loads(z.read('10-build-input/candidate-original-manifest.json'))
        observed=json.loads(z.read('10c-B6R-01-区域门槛回归.json'))
    b.check(set(extras)==set(BASES),'candidate owners')
    trial={x['host']:k for k,rows in extras.items() for x in rows}
    b.check(len(trial)==12,'candidate inventory')
    records=[dict(id=k,host=x['host'],region=REGIONS[k],ownerRoot=BASES[k],
                  proof=x['proof'],status='manual-review',basis='current owner root region; independent regional evidence still required')
             for k,items in extras.items() for x in items]
    lookup={(r['client'],r['region']):r for r in observed}
    b.check(len(lookup)==10,'DOT regional sample inventory')
    reports=[];rendered={}
    for c in CLIENTS:
        yaml=c in ('Stash','mihomo')
        def get(key):
            p=c+('/classical/' if yaml else '/combined/')+key+('.yaml' if yaml else '.list')
            raw=(root/p).read_bytes()
            b.check(b.digest(raw)==m['files'][p]['sha256'],p)
            return p,{(t,v) for t,v in decode_combined(raw,yaml) if t in ('DOMAIN','DOMAIN-SUFFIX') and ',' not in v}
        regions={k:get(k)[1] for k in LIMITS}
        idx={}
        for k,rows in regions.items():
            idx[k]=Index();idx[k].add(0,k,rows)
        for r in records:
            h,region,owner=r['host'],r['region'],r['ownerRoot']
            other=next(k for k in regions if k!=region)
            b.check(idx[region].classify(('DOMAIN-SUFFIX',owner))[0]=='covered' and
                    idx[other].classify(('DOMAIN-SUFFIX',owner))[0]=='absent',(owner,'owner region'))
            b.check(all(i.classify(('DOMAIN',h))[0]=='absent' for i in idx.values()),h)
            trace(({},{}),c,h,[])
        for region,(target,limit) in LIMITS.items():
            p,old=get(target)
            region_path,_=get(region)
            additions={('DOMAIN',h) for h,k in trial.items()
                       if m['files'][p]['aliasOf'].split('/')[-1].split('.')[0] in closure(m['services'],k)}
            base10={r for r in additions if trial[r[1]] in ('cern','snapcraft')}
            expanded=old|additions
            fixed=counts(old,regions[region]);b5=counts(old|base10,regions[region]);b6=counts(expanded,regions[region])
            d=lookup[c,region]
            for label,stats in [('fixed',fixed),('isolated_B5R_10',b5),('isolated_B6R_12',b6)]:
                expected=d['states'][label]
                b.check(all(expected[k]==v for k,v in stats.items()),(c,region,label))
            for label,manifest in [('fixed',m),('isolated_B6R_12',actual)]:
                inp=[['target',target,manifest['files'][p]['sha256']],['selected',region,manifest['files'][region_path]['sha256']]]
                b.check(b.digest(json.dumps(inp).encode())==d['states'][label]['inputHash'],(c,label))
            minimal=regions[region]|({('DOMAIN','get.bandcamp.help')} if region=='overseas-regional' else set())
            full=regions[region]|{('DOMAIN',r['host']) for r in records if r['region']==region}
            cm=counts(expanded,minimal);cf=counts(expanded,full)
            b.check(cf['absent']==fixed['absent'] and cm['absent']<=limit,(c,region))
            checkidx=Index();checkidx.add(0,region,full)
            for r in records:
                h=r['host']
                if r['region']==region:
                    b.check(checkidx.classify(('DOMAIN',h))[0]=='covered',h)
                    for neg in ('sub.'+h,'not'+h,h+'.invalid',h.split('.',1)[1]):
                        b.check(checkidx.classify(('DOMAIN',neg))[0]==idx[region].classify(('DOMAIN',neg))[0],neg)
                else:b.check(checkidx.classify(('DOMAIN',h))[0]=='absent',h)
            new_exact=sorted(full-regions[region])
            ordered=list(decode_combined((root/region_path).read_bytes(),yaml))
            b.check(set(ordered)==regions[region] and len(ordered)==len(regions[region]),region)
            for old_form,new_form in zip(formats(ordered),formats(ordered+new_exact)):
                client,fmt,part,body=new_form
                if client!=c:continue
                p=client+'/'+fmt+'/'+region+('.yaml' if client in ('Stash','mihomo') else '.list')
                original=old_form[3]
                b.check(b.digest(original.encode())==m['files'][p]['sha256'] and body.startswith(original),p)
                rendered[p]=dict(before=b.digest(original.encode()),after=b.digest(body.encode()),rows=len(part),added=len(new_exact))
            reports.append(dict(client=c,region=region,limit=limit,fixed=fixed,b5r=b5,b6r=b6,
                                minimalShadow=cm,all12Shadow=cf,originalPass=b6['absent']<=limit,
                                candidateApproved=False))
    b.check(sum(not r['originalPass'] for r in reports)==5,'release block')
    out.mkdir(parents=True)
    (out/'regional-trial.json').write_text(json.dumps(dict(reports=reports,proposals=records,
        renderHashes=rendered,releaseBlocked=True,publish=False),indent=2,ensure_ascii=False)+'\n')
    print('regional',[(x['region'],x['fixed']['absent'],x['b6r']['absent'],x['minimalShadow']['absent'],x['all12Shadow']['absent']) for x in reports if x['client']=='Surge'])
if __name__=='__main__':run(*map(Path,sys.argv[1:]))
