"""Read-only live check; changed material is staged only after authorization review."""
import sys,datetime,json
from pathlib import Path as P
sys.path.insert(0,str(P.cwd()))
from build.native import load,parse,digest,stats,require
from build.verify import get
from build.source_signals import signal,authority,ok
from build.review_diff import evidence
def check(strict=False,stage=False,fetch=get):
    r,raw,lic,old=load()
    licensed=authority(fetch,r['licenseUrl'],r['licenseSha256'],'sukka/license')
    pins=True
    if strict and r.get('sourceCommit'):
        pins=all([authority(fetch,r['sourceUrl'],r['sha256'],'sukka/pin'),
                  authority(fetch,r['licenseSourceUrl'],r['licenseSha256'],'sukka/license-pin')])
    try:
        new=fetch(r['liveUrl']);license=lic
        lines,ver=parse(new)
        ok('sukka','availability')
        if new==raw:ok('sukka','data')
        a,b=set(old),set(lines)
        same=(digest(new)==r['sha256'] and digest(license)==r['licenseSha256'] and licensed)
        if new!=raw:
            large=len(a-b)>len(a)*.1 or len(b-a)>len(a)*.2
            signal('drift','sukka','latest candidate changed','large-change' if large else 'change' if a!=b else 'byte-change',
                   before=r['sha256'],after=digest(new),added=len(b-a),removed=len(a-b),version=ver)
            evidence('native','sukka',r['sha256'],digest(new),a,b,version=ver)
        age=datetime.datetime.now(datetime.timezone.utc)-datetime.datetime.fromisoformat(ver.replace('Z','+00:00'))
        fresh=datetime.timedelta(hours=-1)<=age<=datetime.timedelta(hours=72)
        if fresh:ok('sukka','stale')
        print('Sukka IP:', 'unchanged' if same else f'changed +{len(b-a)} -{len(a-b)}; license verified={licensed}', 'age hours',round(age.total_seconds()/3600,1),stats(lines))
        if not same and stage:
            require(licensed,'license not verified')
            target=P('.audit')/('sukka-ip-'+digest(new));target.mkdir(parents=True,exist_ok=False)
            (target/'sukka-reject-ip.txt').write_bytes(new)
            (target/'LICENSE.sukka').write_bytes(license)
            r.update(sourceCommit=None,sourceUrl=r['liveUrl'],version=ver,count=len(lines),sha256=digest(new))
            (target/'lock.json').write_text(json.dumps(r,indent=2)+'\n')
            (target/'changes.json').write_text(json.dumps(dict(added=sorted(b-a),removed=sorted(a-b),stats=stats(lines)),indent=2)+'\n')
            print('isolated candidate:',target)
        if not fresh:signal('drift','sukka','latest snapshot outside freshness window','stale',version=ver)

        if not same or not fresh:print('::warning::Sukka source changed/stale; review or retain approved Stable')
        return int(strict and (not same or not fresh or not pins))
    except Exception as e:
        signal('drift','sukka','latest candidate unavailable/invalid','availability')
        print('::warning::Sukka native IP source unavailable/invalid; retain approved Stable:',type(e).__name__,str(e)[:200])
        return int(strict or stage)
if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--strict',action='store_true');p.add_argument('--stage',action='store_true');a=p.parse_args();raise SystemExit(check(a.strict,a.stage))
