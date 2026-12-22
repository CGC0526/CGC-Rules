"""Release risk classification bound to the last published source, never to live bytes."""
import json
import re
import subprocess
from pathlib import Path

SHA = re.compile(r'[a-f0-9]{40}')
FAMILIES = frozenset(('v2fly','network','bulk','native','compat','geox','regional'))

def git(*args):
    return subprocess.check_output(['git', *args], text=True).strip()

def ensure_commit(sha):
    if not SHA.fullmatch(sha):
        raise ValueError('invalid baseline SHA')
    if subprocess.run(['git','cat-file','-e',sha+'^{commit}'],
                      stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode:
        subprocess.run(['git','fetch','--no-tags','--depth=1','origin',sha],check=True)

def families(path):
    if path.startswith('sources/compat/'):
        return {'compat','geox'}
    if path.startswith('sources/bulk/'):
        return {'bulk','compat'}
    if path.startswith('sources/native/'):
        return {'native','compat'}
    if path.startswith('sources/network-data/') or path=='sources/network-lock.json':
        return {'network','compat','geox'}
    if path.startswith('sources/region-fallback/') or path in ('sources/region-classification.json','sources/LICENSE.dnsmasq-china-list'):
        return {'regional'}
    if path=='sources/LICENSE.v2fly':
        return {'v2fly','regional'}
    if path.startswith('sources/data/') or path in ('sources/telegram.txt','sources/lock.json'):
        return {'v2fly'}
    # Unknown inputs and licensing metadata must not silently bypass a gate.
    return set(FAMILIES)

# Reviewed build graph: services.tsv routes @cn-bgp-ip directly to the
# network compiler. Neither compat reusePath nor GeoX consumes those files.
# This anchor certifies dependency edges only. Stable remains the data baseline.
GRAPH = '52440f8f63f866d48efc269ac2c081f532371588'
NETWORK_LOCK = 'sources/network-lock.json'
BGP_DATA = 'sources/network-data/cn-bgp-ip.txt'

def bgp_rotation(old, new, approved, raw):
    import hashlib
    key = 'cn-bgp-ip'
    for lock in (old, new, approved):
        if not isinstance(lock, dict) or not isinstance(lock.get(key), dict):
            return False
    def static(lock):
        row = {k:v for k,v in lock[key].items() if k not in ('sha256','version','url')}
        return dict(lock, **{key:row})
    if not static(old) == static(new) == static(approved):
        return False
    for row in (old[key], new[key]):
        version = row.get('version')
        if not isinstance(version,str) or not SHA.fullmatch(version):
            return False
        if row.get('url') != 'https://raw.githubusercontent.com/gaoyifan/china-operator-ip/'+version+'/china46.txt':
            return False
    return (new[key]['path']==BGP_DATA and old[key]['version']!=new[key]['version']
            and old[key]['sha256']!=new[key]['sha256']
            and hashlib.sha256(raw).hexdigest()==new[key]['sha256'])

def independent_network(old, current, paths):
    if set(paths) != {NETWORK_LOCK,BGP_DATA}:
        return False
    try:
        ensure_commit(GRAPH)
        # Any new consumer, selector, metadata, or shared input invalidates
        # the proof. Never infer independence from the name of a dataset.
        changed = git('diff','--no-renames','--name-only',GRAPH,current,'--',
                      'build','rules','profiles','overrides','sources','LICENSE').splitlines()
        if set(changed) - {NETWORK_LOCK,BGP_DATA,'build/source_gate.py'}:
            return False
        for path in (NETWORK_LOCK,BGP_DATA):
            if not git('ls-tree',current,'--',path).startswith('100644 blob '):
                return False
        def unique(pairs):
            if len(dict(pairs)) != len(pairs):
                raise ValueError('duplicate lock key')
            return dict(pairs)
        def lock(ref):
            return json.loads(git('show',ref+':'+NETWORK_LOCK),object_pairs_hook=unique)
        raw = subprocess.check_output(['git','show',current+':'+BGP_DATA])
        return bgp_rotation(lock(old),lock(current),lock(GRAPH),raw)
    except (subprocess.CalledProcessError,ValueError,KeyError,TypeError):
        return False


def baseline(prior):
    ensure_commit(prior)
    published=json.loads(git('show',prior+':manifest.json'))
    old=published['source']
    ensure_commit(old)
    current=git('rev-parse','HEAD')
    if (git('status','--porcelain','--untracked-files=all','--','sources','LICENSE')
            or git('ls-files','--others','--','sources','LICENSE')):
        raise ValueError('source inputs are not a clean committed tree')
    paths=git('diff','--name-only','--no-renames',old,current,'--','sources','LICENSE').splitlines()
    changed=set().union(*(families(p) for p in paths))
    independent = independent_network(old,current,paths)
    if independent:
        changed = {'network'}
    return dict(dependencyProof=GRAPH if independent else None,priorStable=prior,priorSource=old,candidateSource=current,
                changedPaths=paths,changedFamilies=sorted(changed))

def decide(row, changed):
    """Unknown outcomes, crashes, authority faults and immutable regional errors fail closed."""
    name,status=row['source'],row['status']
    signals=row.get('signals',[])
    if (status not in (0,1) or row.get('invalidSignals') or
            any('Traceback (most recent call last)' in line for line in row['evidence'])):
        return 'block', 'checker failed or produced invalid evidence'
    if any(s['kind']=='critical' for s in signals):
        return 'block', 'license, identity or immutable evidence requires review'
    if status==0 and not signals:
        return 'pass', 'checks succeeded'
    if status==0 or not signals:
        return 'block', 'inconsistent or unclassified checker result'
    if name=='regional' or name in changed:
        return 'block', 'immutable regional evidence or changed source must pass strict review'
    return 'retain', 'unchanged stable input; keep latest candidate quarantined'

def decisions(queue, context):
    if {row['source'] for row in queue}!=FAMILIES or len(queue)!=len(FAMILIES):
        raise ValueError('incomplete source observation')
    result={}
    for row in queue:
        state,reason=decide(row,context['changedFamilies'])
        result[row['source']]=dict(state=state,reason=reason)
    return result

def pinned_requests(family):
    """Revalidate fixed upstream evidence for a changed input family.
    Direct official endpoints without immutable revisions remain hash-locked and
    must already have passed the strict live check.
    """
    def read(name):
        return json.loads(Path(name).read_text())
    def fixed(url, digest, live=None):
        if url==live:
            return []
        if not re.fullmatch(r'https://raw\.githubusercontent\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+/[a-f0-9]{40}/[^?#]+', url):
            raise ValueError('non-immutable source URL')
        if not re.fullmatch('[a-f0-9]{64}', digest):
            raise ValueError('invalid upstream digest')
        return [(url,digest)]
    requests=[]
    if family=='v2fly':
        lock=read('sources/lock.json')
        base='https://raw.githubusercontent.com/'+lock['project']+'/'+lock['commit']+'/'
        for path,digest in lock['hashes'].items():
            if path=='sources/telegram.txt':
                continue
            requests.extend(fixed(base+('LICENSE' if path=='sources/LICENSE.v2fly' else path.removeprefix('sources/')),digest))
    elif family=='network':
        for row in read('sources/network-lock.json').values():
            requests.extend(fixed(row['url'],row['sha256'],row['liveUrl']))
    elif family=='compat':
        for row in read('sources/compat/lock.json').values():
            url=row['sourceUrl']
            if not row['pinnedExact'] and row['project']!='SukkaLab/ruleset.skk.moe':
                raise ValueError('unexpected mutable compatibility input')
            requests.extend(fixed(url,row['sha256'],None if row['pinnedExact'] else row['liveUrl']))
        for row in read('sources/compat/source-projects.json').values():
            if row.get('documentation'):
                requests.extend(fixed(row['documentation'],row['documentationSha256']))
            if row.get('licenseSourceUrl'):
                requests.extend(fixed(row['licenseSourceUrl'],row['licenseSha256']))
    elif family=='geox':
        lock=read('sources/compat/geox-primary.json')
        base='https://raw.githubusercontent.com/Loyalsoldier/geoip/'+lock['geoip']['revision']+'/'
        for row in lock['geoip']['entries'].values():
            requests.extend(fixed(base+row['path'],row['sha256']))
    # Bulk and native check pinned bytes inside their observers.
    # Regional always independently reproduces the immutable upstream selection.
    return sorted(set(requests))

def verify_new_pins(family, fetch=None):
    from concurrent.futures import ThreadPoolExecutor
    from verify import get
    fetch=fetch or get
    requests=pinned_requests(family)
    def verify(pair):
        url,digest=pair
        import hashlib
        if hashlib.sha256(fetch(url)).hexdigest()!=digest:
            raise ValueError('fixed source digest mismatch: '+url)
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(verify,requests))
    if family=='geox':
        # The independent comparison asset is also bound to its locked digest.
        from geox_watch import asset
        lock=json.loads(Path('sources/compat/geox-primary.json').read_text())['geosite']
        asset(lock['assetUrl'],lock['sha256'])
    return len(requests)+(family=='geox')
