"""Check the direct GeoX primary inputs independently of the producer mirror."""
import json,sys,hashlib,gzip
from pathlib import Path
from urllib.request import build_opener,HTTPRedirectHandler,Request
from urllib.parse import urlsplit
sys.path.insert(0,str(Path.cwd()))
from build.verify import get
from build.source_signals import signal,ok
from build.review_diff import evidence
from build.geox_primary import decode,transform
class AssetRedirect(HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        u=urlsplit(newurl)
        if u.scheme!='https' or u.hostname not in ('github.com','release-assets.githubusercontent.com','objects.githubusercontent.com'):raise ValueError('unexpected asset redirect')
        return super().redirect_request(req,fp,code,msg,headers,newurl)
def asset(url,expected):
    u=urlsplit(url)
    if u.scheme!='https' or u.hostname!='github.com' or not u.path.startswith('/Loyalsoldier/v2ray-rules-dat/releases/download/'):raise ValueError('unexpected asset source')
    with build_opener(AssetRedirect).open(Request(url,headers={'User-Agent':'CGC-Rules-primary'}),timeout=45) as f:raw=f.read(32_000_001)
    if len(raw)>32_000_000 or hashlib.sha256(raw).hexdigest()!=expected:raise ValueError('asset size/digest')
    return raw
def check(strict=False):
    m=json.loads(Path('sources/compat/geox-primary.json').read_text())
    notes=[]
    try:
        release=json.loads(get('https://api.github.com/repos/Loyalsoldier/v2ray-rules-dat/releases/latest'))
        a=next(x for x in release['assets'] if x['name']=='geosite.dat')
        d=a['digest'];assert d.startswith('sha256:') and len(d)==71
        if d[7:]==m['geosite']['sha256']:
            print('GeoSite primary unchanged',release['tag_name'])
            for k in m['geosite']['comparison']:ok(k,'data','availability')
        else:
            raw=asset(a['browser_download_url'],d[7:])
            old=m['geosite']['comparison'];ds=decode(raw,[v['name'] for v in old.values()])
            locked=json.loads(gzip.decompress(Path('sources/compat/geox-selection.json.gz').read_bytes()))
            changed=[]
            for k,r in old.items():
                try:values=transform(ds,r['name']);h=hashlib.sha256(('\n'.join(values)+'\n').encode()).hexdigest()
                except KeyError:h='missing';values=[]
                if h!=r['selectorSha256']:
                    changed.append(k)
                    signal('drift',k,'GeoSite selected source changed','scope-change',before=r['selectorSha256'],after=h,version=release['tag_name'])
                    evidence('geox',k,r['selectorSha256'],h,transform(locked,r['name']),values,version=release['tag_name'])
                else:ok(k,'data')
                ok(k,'availability')
            if changed:notes.append('GeoSite selected sources changed: '+', '.join(changed))
            else:print('GeoSite upstream new release; selected data unchanged')
        ok('geosite','availability')
    except Exception as e:
        notes.append('GeoSite primary unavailable or invalid: '+type(e).__name__)
        signal('drift','geosite','GeoSite primary unavailable or invalid','availability')
    for k,r in m['geoip']['entries'].items():
        try:
            b=get('https://raw.githubusercontent.com/Loyalsoldier/geoip/release/'+r['path'])
            if hashlib.sha256(b).hexdigest()!=r['sha256']:
                notes.append('GeoIP primary changed: '+k)
                signal('drift',k,'GeoIP primary changed','scope-change',before=r['sha256'],after=hashlib.sha256(b).hexdigest())
            else:print('GeoIP primary unchanged',k);ok(k,'data')
            ok(k,'availability')
        except Exception as e:
            notes.append('GeoIP primary unavailable: '+k)
            signal('drift',k,'GeoIP primary unavailable','availability')
    for msg in notes:
        print('::warning::'+msg)
    return int(strict and bool(notes))
if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--strict',action='store_true');a=p.parse_args();raise SystemExit(check(a.strict))
