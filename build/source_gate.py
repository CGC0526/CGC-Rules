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


# The bulk filter has one compatibility entry which reuses its *same* output
# path. A synchronized selector-lock rotation is not a GeoX data update.
# This anchor certifies the reviewed producer/consumer edges, not new data.
BULK_GRAPH = '871702daf96f1c7f527781b6351bea8961aae399'
BULK_LOCK = 'sources/bulk/lock.json'
BULK_DATA = 'sources/bulk/hagezi-light.txt.gz'
COMPAT_LOCK = 'sources/compat/lock.json'
BULK_ALIAS = 'equivalent-ads-hagezi-light-hagezi'
BULK_PATHS = frozenset((BULK_LOCK, BULK_DATA, COMPAT_LOCK))

def bulk_rotation(old, new, old_compat, new_compat, old_raw, new_raw, protect):
    """Prove a same-source bulk rotation and its sole equivalent-alias record."""
    import hashlib
    import sys
    # The CLI runs as python build/upstream.py, with build/ on sys.path.
    # bulk.parse also needs the package root for build.compile.
    root = str(Path(__file__).resolve().parent.parent)
    try:
        if root not in sys.path:
            sys.path.insert(0, root)
        from build.bulk import parse as parse_bulk
        from build.compat import semantic
        dynamic = {'commit','version','sourceUrl','licenseSourceUrl','count','sha256'}
        alias_dynamic = {'sourceRevision','sourceUrl','sha256','count','selectorSha256','semanticSha256','types'}
        def static(row, fields):
            return {k:v for k,v in row.items() if k not in fields}
        if set(old) != set(new) or static(old,dynamic) != static(new,dynamic):
            return False
        if set(old_compat) != set(new_compat) or BULK_ALIAS not in old_compat:
            return False
        if any(old_compat[k] != new_compat[k] for k in old_compat if k != BULK_ALIAS):
            return False
        a,b=old_compat[BULK_ALIAS],new_compat[BULK_ALIAS]
        if set(a)!=set(b) or static(a,alias_dynamic)!=static(b,alias_dynamic):
            return False
        if old['id']!='ads-hagezi-light' or old['project']!='hagezi/dns-blocklists' or old['license']!='GPL-3.0':
            return False
        if a['reusePath']!='Surge/domain/ads-hagezi-light.list' or a['outputPath']!=a['reusePath'] or a['ruleType']!='DOMAIN-SET' or a['project']!=old['project'] or a['pinnedExact'] is not True:
            return False
        if old['commit']==new['commit'] or old['sha256']==new['sha256']:
            return False
        for row,alias,raw in ((old,a,old_raw),(new,b,new_raw)):
            if not SHA.fullmatch(row['commit']):
                return False
            base='https://raw.githubusercontent.com/hagezi/dns-blocklists/'
            if row['sourceUrl'] != base+row['commit']+'/wildcard/light-onlydomains.txt' or row['licenseSourceUrl']!=base+row['commit']+'/LICENSE':
                return False
            vals,version=parse_bulk(raw)
            if hashlib.sha256(raw).hexdigest()!=row['sha256'] or row['count']!=len(vals) or row['version']!=version or set(vals)&protect:
                return False
            selectors=hashlib.sha256(('\n'.join(vals)+'\n').encode()).hexdigest()
            semantics=semantic([('DOMAIN',v,()) for v in vals])
            if (alias['liveUrl'],alias['sourceUrl'],alias['sourceRevision'],alias['sha256'],alias['count'])!=(row['liveUrl'],row['sourceUrl'],row['commit'],row['sha256'],row['count']):
                return False
            if alias['selectorSha256']!=selectors or alias['semanticSha256']!=semantics or alias['types']!={'DOMAIN-SET':len(vals)}:
                return False
        return True
    except (ValueError,KeyError,TypeError,AttributeError,ImportError,UnicodeError):
        return False

def independent_bulk(old,current,paths):
    """Fail closed if any producer, consumer, other lock or proof changes."""
    if set(paths)!=BULK_PATHS:
        return False
    try:
        import gzip,io
        ensure_commit(BULK_GRAPH)
        # An independently verified reference-only revision (evidence.json)
        # may coexist, but it cannot change the bulk/alias evidence itself.
        allow=set(BULK_PATHS)|{'build/source_gate.py','overrides/evidence.json'}
        for ref in (old,current):
            changed=git('diff','--no-renames','--name-only',BULK_GRAPH,ref,'--',
                        'build','rules','profiles','overrides','sources','LICENSE').splitlines()
            if set(changed)-allow:
                return False
            for path in BULK_PATHS:
                if not git('ls-tree',ref,'--',path).startswith('100644 blob '):
                    return False
        def unique(pairs):
            if len(dict(pairs))!=len(pairs):raise ValueError('duplicate lock key')
            return dict(pairs)
        def raw(ref,path):
            return subprocess.check_output(['git','show',ref+':'+path])
        def lock(ref,path):
            return json.loads(raw(ref,path),object_pairs_hook=unique)
        def unpack(ref):
            with gzip.GzipFile(fileobj=io.BytesIO(raw(ref,BULK_DATA))) as f:
                value=f.read(8_000_001)
            if len(value)>8_000_000:raise ValueError('bulk size')
            return value
        anchor_e=lock(BULK_GRAPH,'overrides/evidence.json')
        for ref in (old,current):
            e=lock(ref,'overrides/evidence.json')
            for k in set(anchor_e)|set(e):
                if k in ('@hagezi-light','@'+BULK_ALIAS) or k.startswith('@compat-'):
                    if anchor_e.get(k)!=e.get(k):
                        return False
        protect=set(raw(current,'overrides/protect.txt').decode().splitlines())
        return bulk_rotation(lock(old,BULK_LOCK),lock(current,BULK_LOCK),
                             lock(old,COMPAT_LOCK),lock(current,COMPAT_LOCK),
                             unpack(old),unpack(current),protect)
    except (subprocess.CalledProcessError,ValueError,KeyError,TypeError,OSError,EOFError,UnicodeError):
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
    bulk_independent = independent_bulk(old,current,paths)
    if independent:
        changed = {'network'}
    elif bulk_independent:
        changed = {'bulk'}
    return dict(dependencyProof=GRAPH if independent else BULK_GRAPH if bulk_independent else None,priorStable=prior,priorSource=old,candidateSource=current,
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
    def fixed(url, digest, live=None, hagezi_mirror=False):
        if url==live:
            return []
        if not (re.fullmatch(r'https://raw\.githubusercontent\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+/[a-f0-9]{40}/[^?#]+', url) or (hagezi_mirror and re.fullmatch(r'https://gitlab\.com/hagezi/mirror/-/raw/[a-f0-9]{40}/(?:dns-blocklists/wildcard/light-onlydomains\.txt|README\.md|LICENSE)',url))):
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
            requests.extend(fixed(url,row['sha256'],None if row['pinnedExact'] else row['liveUrl'],
                                  row['project']=='hagezi/dns-blocklists' and row.get('reusePath')=='Surge/domain/ads-hagezi-light.list'))
        for project,row in read('sources/compat/source-projects.json').items():
            if row.get('documentation'):
                requests.extend(fixed(row['documentation'],row['documentationSha256'],hagezi_mirror=project=='hagezi/dns-blocklists'))
            if row.get('licenseSourceUrl'):
                requests.extend(fixed(row['licenseSourceUrl'],row['licenseSha256'],hagezi_mirror=project=='hagezi/dns-blocklists'))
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
