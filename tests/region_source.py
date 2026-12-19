"""Compare committed regional remainders to the same official V2Fly release."""
import argparse,hashlib,json,re
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler,Request,build_opener
from pathlib import Path as P
MAX=18_000_000
ROOT=P('sources/region-fallback')
class AssetRedirect(HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,url):
        u=urlsplit(url)
        if u.scheme!='https' or u.hostname not in ('github.com','release-assets.githubusercontent.com','objects.githubusercontent.com'):
            raise ValueError('unexpected asset redirect')
        return super().redirect_request(req,fp,code,msg,headers,url)
def fetch(tag):
    if not re.fullmatch(r'[0-9]{14}',tag):raise ValueError('invalid tag')
    url=f'https://github.com/v2fly/domain-list-community/releases/download/{tag}/dlc.dat_plain.yml'
    with build_opener(AssetRedirect()).open(Request(url,headers={'User-Agent':'CGC-Rules regional-source review'}),timeout=45) as r:
        return r.read(MAX+1)
def parse(raw,wanted):
    current=None; groups={}; counts={}
    for line in raw.decode('utf-8').splitlines():
        if line.startswith('  - name: '):
            current=json.loads(line[10:]).upper()
            if current in wanted:
                if current in groups:raise ValueError('duplicate source category')
                groups[current]=[]
        elif current in wanted:
            if line.startswith('    length: '):
                counts[current]=int(line[12:])
            elif line.startswith('      - '):
                groups[current].append(json.loads(line[8:]))
    if set(groups)!=set(wanted) or set(counts)!=set(wanted):raise ValueError('missing source category')
    for k,vals in groups.items():
        if len(vals)!=counts[k]:raise ValueError('export length '+k)
    return groups
def check(raw,lock):
    if not 0<len(raw)<=MAX or hashlib.sha256(raw).hexdigest()!=lock['exportSha256']:
        raise ValueError('published export digest')
    d=parse(raw,{r['category'] for r in lock['sets'].values()})
    for k,r in lock['sets'].items():
        official=d[r['category']]
        allowed={s.partition('@')[0] for s in official}
        data=ROOT/(k+'.tsv')
        local=data.read_bytes()
        if hashlib.sha256(local).hexdigest()!=r['sha256']:raise ValueError('snapshot digest')
        lines=local.decode('ascii').splitlines()
        picked={t+':'+v for t,v,_ in (s.split('\t') for s in lines)}
        if len(picked)!=len(lines) or len(lines)!=r['rows'] or not picked<=allowed:raise ValueError('snapshot beyond official source')
        print(f"{k}: all {len(lines)} selected selectors occur in the official {len(official)}-row category.")
if __name__=='__main__':
    p=argparse.ArgumentParser();g=p.add_mutually_exclusive_group(required=True);g.add_argument('--online',action='store_true');g.add_argument('--file',type=P)
    a=p.parse_args();lock=json.loads((ROOT/'lock.json').read_text())
    check(fetch(lock['releaseTag']) if a.online else a.file.read_bytes(),lock)
