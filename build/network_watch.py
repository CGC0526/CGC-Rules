"""Read-only health check for network datasets. No automatic adoption."""
import json,hashlib,ipaddress
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
if __package__:
    from .verify import get
    from .source_signals import signal,authority,ok
    from .review_diff import evidence
else:
    from verify import get
    from source_signals import signal,authority,ok
    from review_diff import evidence
def digest(raw):return hashlib.sha256(raw).hexdigest()
def extract(raw,fmt):
    if fmt=='voice-json':
        doc=json.loads(raw)
        if not isinstance(doc['creationTime'],str):raise ValueError('missing version')
        vals=[next(iter(x.values())) for x in doc['prefixes'] if len(x)==1 and set(x)<= {'ipv4Prefix','ipv6Prefix'}]
        if len(vals)!=len(doc['prefixes']):raise ValueError('bad voice prefix')
    elif fmt=='bogus-nxdomain':
        vals=[]
        for line in raw.decode().splitlines():
            if not line.strip() or line.lstrip().startswith('#'):continue
            prefix,sep,value=line.partition('=')
            if prefix!='bogus-nxdomain' or not sep:raise ValueError('invalid directive')
            addr=ipaddress.ip_address(value.split('#',1)[0].strip())
            vals.append(str(ipaddress.ip_network(addr)))
    elif fmt=='lines':vals=raw.decode().splitlines()
    else:raise ValueError('unknown format')
    if not vals or len(vals)!=len(set(vals)):raise ValueError('empty or duplicate prefixes')
    for value in vals:
        n=ipaddress.ip_network(value,strict=True)
        if str(n)!=value or not n.is_global:raise ValueError('noncanonical or nonpublic prefix')
    return set(vals)
def uncovered(left, right):
    """Return disjoint CIDRs for left minus right, preserving address family."""
    left, right = ([ipaddress.ip_network(x) for x in values] for values in (left, right))
    result=[]
    for version, address in [(4,ipaddress.IPv4Address),(6,ipaddress.IPv6Address)]:
        def ranges(items):
            return [(int(n.network_address),int(n.broadcast_address))
                    for n in ipaddress.collapse_addresses(x for x in items if x.version==version)]
        intervals=ranges(right)
        j=0
        def emit(a,b):
            if a<=b:
                result.extend(str(n) for n in ipaddress.summarize_address_range(address(a),address(b)))
        for start,end in ranges(left):
            while j<len(intervals) and intervals[j][1]<start:
                j+=1
            while j<len(intervals) and intervals[j][0]<=end:
                lo,hi=intervals[j]
                emit(start,lo-1)
                start=max(start,hi+1)
                if hi>=end:
                    break
                j+=1
            emit(start,end)
    return result

def expands_substantially(previous,gained):
    """Assess union size per address family, not raw CIDR count. No floats/128-bit JSON."""
    for version in (4,6):
        old=list(ipaddress.collapse_addresses(n for n in map(ipaddress.ip_network,previous) if n.version==version))
        growth=sum(n.num_addresses for n in map(ipaddress.ip_network,gained) if n.version==version)
        size=sum(n.num_addresses for n in old)
        if growth*5>size:return True
    return False

def probe(id_,r,fetch=get):
    old=Path(r['path']).read_bytes()
    if digest(old)!=r['sha256']:raise ValueError('local snapshot hash')
    licensed=not r.get('licenseUrl') or authority(fetch,r['licenseUrl'],r['licenseSha256'],id_+'/license')
    try:
        new=fetch(r['liveUrl'])
        a,b=extract(old,r['format']),extract(new,r['format'])
        ok(id_,'availability')
        if digest(new)==r['sha256']:ok(id_,'data')
        notes=[]
        if not licensed:notes.append('license check requires review')
        if digest(new)!=r['sha256']:
            lost,gained=uncovered(a,b),uncovered(b,a)
            withdrew=r['selection']!='all' and bool(set(r['selection'])-b)
            large=len(a-b)>len(a)*.1 or len(b-a)>len(a)*.2
            code='withdrawal' if withdrew else 'large-change' if large else 'scope-change' if lost or expands_substantially(a,gained) else 'change' if a!=b else 'byte-change'
            signal('drift',id_,'latest network bytes changed',code,before=r['sha256'],after=digest(new),
                   added=len(b-a),removed=len(a-b),lostRanges=len(lost),gainedRanges=len(gained))
            evidence('network',id_,r['sha256'],digest(new),a,b,lostRanges=lost[:256],gainedRanges=gained[:256],
                     lostRangeCount=len(lost),gainedRangeCount=len(gained),selectionWithdrawn=withdrew)
            notes.append(f'source changed +{len(b-a)} -{len(a-b)}; review')
        if a!=b:
            for label,delta in [('lost',lost),('gained',gained)]:
                notes.append(f'upstream {label} {len(delta)} CIDRs: '+','.join(delta[:12])+(' ...' if len(delta)>12 else ''))
        if r['selection']!='all' and set(r['selection'])-b:notes.append('selected prefix withdrawn; review')
        return id_, '; '.join(notes) or 'unchanged'
    except Exception as e:
        signal('drift',id_,'latest network candidate unavailable/invalid','availability')
        return id_, 'unavailable or invalid; retain last approved snapshot: '+type(e).__name__
def main(strict=False):
    records=json.loads(Path('sources/network-lock.json').read_text())
    with ThreadPoolExecutor(4) as pool:rows=list(pool.map(lambda it:probe(*it),records.items()))
    for k,msg in rows:
        print(k,msg)
        if msg!='unchanged':print(f'::warning::{k}: {msg}')
    import os
    if os.getenv('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'],'a') as f:
            print('## Network inputs (read-only, no promotion)',file=f)
            for k,msg in rows:print(f'- {k}: {msg}',file=f)
    return 1 if strict and any(msg!='unchanged' for _,msg in rows) else 0
if __name__=='__main__':
    import argparse
    ap=argparse.ArgumentParser();ap.add_argument('--strict',action='store_true');args=ap.parse_args();raise SystemExit(main(args.strict))
