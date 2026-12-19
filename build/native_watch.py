"""Read-only live check; changed material is staged only after authorization review."""
import sys,datetime,json
from pathlib import Path as P
sys.path.insert(0,str(P.cwd()))
from build.native import load,parse,digest,stats,require
from build.verify import get
def check(strict=False,stage=False,fetch=get):
    r,raw,lic,old=load()
    try:
        new=fetch(r['liveUrl']);license=fetch(r['licenseUrl'])
        lines,ver=parse(new)
        a,b=set(old),set(lines)
        same=(digest(new)==r['sha256'] and digest(license)==r['licenseSha256'])
        age=datetime.datetime.now(datetime.timezone.utc)-datetime.datetime.fromisoformat(ver.replace('Z','+00:00'))
        fresh=datetime.timedelta(hours=-1)<=age<=datetime.timedelta(hours=72)
        print('Sukka IP:', 'unchanged' if same else f'changed +{len(b-a)} -{len(a-b)}; license changed={license!=lic}', 'age hours',round(age.total_seconds()/3600,1),stats(lines))
        if not same and stage:
            require(license==lic,'license changed')
            target=P('.audit')/('sukka-ip-'+digest(new));target.mkdir(parents=True,exist_ok=False)
            (target/'sukka-reject-ip.txt').write_bytes(new)
            (target/'LICENSE.sukka').write_bytes(license)
            r.update(sourceCommit=None,sourceUrl=r['liveUrl'],version=ver,count=len(lines),sha256=digest(new))
            (target/'lock.json').write_text(json.dumps(r,indent=2)+'\n')
            (target/'changes.json').write_text(json.dumps(dict(added=sorted(b-a),removed=sorted(a-b),stats=stats(lines)),indent=2)+'\n')
            print('isolated candidate:',target)
        if not same or not fresh:print('::warning::Sukka source changed/stale; review or retain approved Stable')
        return int(strict and (not same or not fresh))
    except Exception as e:
        print('::warning::Sukka native IP source unavailable/invalid; retain approved Stable:',type(e).__name__,str(e)[:200])
        return int(strict or stage)
if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--strict',action='store_true');p.add_argument('--stage',action='store_true');a=p.parse_args();raise SystemExit(check(a.strict,a.stage))
