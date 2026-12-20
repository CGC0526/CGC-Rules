"""Reproduce both regional selections from their immutable upstream snapshots."""
import argparse,hashlib,json,re,sys
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler,Request,build_opener
from pathlib import Path as P
MAX=18_000_000
sys.path.insert(0,'.')
from build.compile import host
from build.region_fallback import DNS_PATH,DNS_RAW,SHARED,intersects,tails
ROOT=P('sources/region-fallback')
PSL=ROOT/'public_suffix_list.dat'

class AssetRedirect(HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,url):
        u=urlsplit(url)
        if u.scheme!='https' or u.hostname not in ('github.com','release-assets.githubusercontent.com','objects.githubusercontent.com','raw.githubusercontent.com'):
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
def selectors(lines):
    """Keep region, telemetry and ad attributes separate from host syntax."""
    rows={}
    for line in lines:
        a,_,attrs=line.partition('@')
        kind,_,value=a.rstrip(':').partition(':')
        if kind not in ('domain','full') or not value:
            continue
        t='DOMAIN-SUFFIX' if kind=='domain' else 'DOMAIN'
        rows.setdefault((t,value),set()).update(v.lstrip('@') for v in attrs.split(',') if v)
    return rows

def hostname(v):
    try:
        return '.' in v and host(v)==v
    except ValueError:
        return False

def suffix_filter(data):
    exact=set(); wildcard=set(); exception=set(); delegated=set()
    for line in data.decode().splitlines():
        l=line.strip()
        if not l or l.startswith('//'):
            continue
        out=exact
        if l.startswith('!'):out=exception;l=l[1:]
        elif l.startswith('*.'):out=wildcard;l=l[2:]
        l=l.encode('idna').decode('ascii').lower()
        out.add(l)
        if out is wildcard:delegated.add(l)
        if out is not exception:delegated.update(tails(l)[1:])
    def too_broad(v,t):
        if (v not in exception and (v in exact or v.split('.',1)[-1] in wildcard)):
            return True
        return t=='DOMAIN-SUFFIX' and v in delegated
    return too_broad

def dnsmasq_parse(data):
    out=set()
    for line in data.decode().splitlines():
        l=line.strip()
        if not l or l.startswith('#'):continue
        match=re.fullmatch(r'server=/([^/]+)/[^/]+',l)
        if not match:raise ValueError('unknown dnsmasq directive')
        out.add(('DOMAIN-SUFFIX',match[1]))
    return out

def local_rows(key):
    return {('DOMAIN-SUFFIX' if t=='domain' else 'DOMAIN',v) for t,v,_ in
            (l.split('\t') for l in (ROOT/(key+'.tsv')).read_text().splitlines())}

def fetch_dnsmasq(commit):
    if not re.fullmatch(r'[a-f0-9]{40}',commit):raise ValueError('invalid dnsmasq commit')
    with build_opener(AssetRedirect()).open(Request(DNS_RAW+commit+'/accelerated-domains.china.conf',
            headers={'User-Agent':'CGC-Rules regional-source review'}),timeout=45) as r:
        return r.read(MAX+1)

def check_raw(raw,hexdigest,label):
    if not 0<len(raw)<=MAX or hashlib.sha256(raw).hexdigest()!=hexdigest:
        raise ValueError(label+' digest')

def selection(raw,dns,lock,old_overseas):
    check_raw(raw,lock['exportSha256'],'V2Fly export')
    check_raw(dns,lock['dnsmasq']['sourceSha256'],'dnsmasq upstream')
    psl=PSL.read_bytes()
    check_raw(psl,lock['pslSha256'],'public suffix snapshot')
    broad=suffix_filter(psl)
    d=parse(raw,{'GEOLOCATION-CN','GEOLOCATION-!CN'})
    official={k:selectors(v) for k,v in d.items()}
    opposite_cn={x for x in official['GEOLOCATION-!CN'] if hostname(x[1])}
    opposite_overseas={x for x in official['GEOLOCATION-CN'] if hostname(x[1])}
    shared={('DOMAIN-SUFFIX',v) for v in SHARED}
    old_mainland=local_rows('mainland-regional')
    dn={x for x in dnsmasq_parse(dns) if hostname(x[1]) and not broad(x[1],x[0])}
    dn-=intersects(dn,old_mainland|old_overseas|opposite_cn|shared)
    # Domain containment inside the same chosen source is redundant, not new coverage.
    dn_suffix={v for _,v in dn}
    dn={x for x in dn if not dn_suffix.intersection(tails(x[1])[1:])}
    oo={x for x,tags in official['GEOLOCATION-!CN'].items() if
            hostname(x[1]) and not broad(x[1],x[0]) and not tags.intersection({'cn','ads','telemetry','aff','tracking'})}
    oo-=intersects(oo,old_overseas|old_mainland|dn|opposite_overseas|shared)
    oo_suffix={v for t,v in oo if t=='DOMAIN-SUFFIX'}
    oo={x for x in oo if not oo_suffix.intersection(tails(x[1])[1 if x[0]=='DOMAIN-SUFFIX' else 0:])}
    return official,dn,oo

def check(raw,lock,dns):
    old_overseas=local_rows('overseas-regional')
    added=P('sources/region-fallback/overseas-v2fly-additions.tsv')
    check_raw(added.read_bytes(),lock['v2flyOverseasAdditionalSha256'],'overseas source additions')
    lines=added.read_text().splitlines()
    add_rows={('DOMAIN-SUFFIX' if t=='domain' else 'DOMAIN',v) for t,v in
              (l.split('\t') for l in lines)}
    if len(add_rows)!=len(lines) or not add_rows<=old_overseas:
        raise ValueError('overseas selected rows lack provenance')
    official,proposed_dn,proposed_oo=selection(raw,dns,lock,old_overseas-add_rows)
    for k,r in lock['sets'].items():
        data=ROOT/(k+'.tsv')
        check_raw(data.read_bytes(),r['sha256'],k)
        picked=local_rows(k)
        if len(picked)!=r['rows'] or not picked<=official[r['category']].keys():
            raise ValueError('snapshot beyond immutable V2Fly source '+k)
        print(f"{k}: {len(picked)} selectors confirmed in the immutable V2Fly category.")
    if {('DOMAIN-SUFFIX',v) for v in DNS_PATH.read_text().splitlines()}!=proposed_dn:
        raise ValueError('dnsmasq recorded and reproduced selections differ')
    if add_rows!=proposed_oo:raise ValueError('overseas recorded and reproduced additions differ')
    print(f'dnsmasq {len(proposed_dn)} additions; overseas V2Fly {len(proposed_oo)} additions; pinned data reproduced.')

if __name__=='__main__':
    p=argparse.ArgumentParser();g=p.add_mutually_exclusive_group(required=True)
    g.add_argument('--online',action='store_true');g.add_argument('--file',type=P)
    p.add_argument('--dnsmasq-file',type=P)
    a=p.parse_args();lock=json.loads((ROOT/'lock.json').read_text())
    if a.file and not a.dnsmasq_file:p.error('--file requires pinned --dnsmasq-file')
    check(fetch(lock['releaseTag']) if a.online else a.file.read_bytes(),lock,
          fetch_dnsmasq(lock['dnsmasq']['commit']) if a.online else a.dnsmasq_file.read_bytes())
