"""Inspect upstream, stage a complete pinned candidate without touching main."""
import sys,json,gzip,subprocess
from pathlib import Path as P
sys.path.insert(0,str(P.cwd()))
from build.bulk import load,parse,digest,require,ROOT
from build.verify import get
from build.source_signals import signal,authority,ok
from build.review_diff import evidence
def check(stage=False,strict=False,fetch=get):
    r,raw,license,old=load()
    licensed=authority(fetch,r['licenseUrl'],r['licenseSha256'],'hagezi/license')
    pins=True
    if strict:
        pins=all([authority(fetch,r['sourceUrl'],r['sha256'],'hagezi/pin'),
                  authority(fetch,r['licenseSourceUrl'],r['licenseSha256'],'hagezi/license-pin')])
    try:
        new=fetch(r['liveUrl']); lic=license
        vals,ver=parse(new)
        ok('hagezi','availability')
        if digest(new)==r['sha256']:ok('hagezi','data')
        a,b=set(old),set(vals)
        protected=set(P('overrides/protect.txt').read_text().splitlines())&b
        same=digest(new)==r['sha256'] and digest(lic)==r['licenseSha256'] and licensed
        if digest(new)!=r['sha256']:
            large=len(a-b)>len(a)*.1 or len(b-a)>len(a)*.2
            code='protected' if protected else 'large-change' if large else 'change' if a!=b else 'byte-change'
            signal('drift','hagezi','latest snapshot changed',code,before=r['sha256'],after=digest(new),
                   added=len(b-a),removed=len(a-b),protected=len(protected),protectedDigest=digest(json.dumps(sorted(protected)).encode()),version=ver)
            evidence('bulk','hagezi',r['sha256'],digest(new),a,b,version=ver,protected=sorted(protected))
        status='unchanged' if same else f'candidate {ver}: +{len(b-a)} -{len(a-b)}; license verified={licensed}; protected matches={len(protected)}'
        print('HaGeZi Light:',status)
        if not same and stage:
            sha=subprocess.check_output(['git','ls-remote','https://github.com/hagezi/dns-blocklists.git','refs/heads/main'],text=True,timeout=30).split()[0]
            require(len(sha)==40,'missing upstream revision')
            base='https://raw.githubusercontent.com/hagezi/dns-blocklists/'+sha
            require(fetch(base+'/wildcard/light-onlydomains.txt')==new and fetch(base+'/LICENSE')==lic,'upstream raced; retry')
            require(licensed and not protected,'license or protected match requires human review')
            target=P('.audit')/('hagezi-'+sha);target.mkdir(parents=True,exist_ok=False)
            (target/'hagezi-light.txt.gz').write_bytes(gzip.compress(new,compresslevel=9,mtime=0))
            (target/'LICENSE.hagezi').write_bytes(lic)
            r.update(commit=sha,version=ver,sourceUrl=base+'/wildcard/light-onlydomains.txt',licenseSourceUrl=base+'/LICENSE',count=len(vals),sha256=digest(new))
            (target/'lock.json').write_text(json.dumps(r,indent=2)+'\n')
            (target/'changes.json').write_text(json.dumps(dict(added=sorted(b-a),removed=sorted(a-b)),indent=2)+'\n')
            print('isolated candidate only:',target)

        if not same:print('::warning::HaGeZi Light requires review; no automatic publication')
        return int(strict and (not same or not pins))
    except Exception as e:
        signal('drift','hagezi','latest candidate unavailable/invalid','availability')
        print('::warning::HaGeZi Light unavailable or invalid; retain approved snapshot:',type(e).__name__,str(e)[:200])
        return int(strict or stage)
if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--strict',action='store_true');p.add_argument('--stage',action='store_true');a=p.parse_args()
    raise SystemExit(check(a.stage,a.strict))
