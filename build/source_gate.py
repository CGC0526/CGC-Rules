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

# One-time, approved transport migration, not a general mirror whitelist.
# Exact commits bind every producer/consumer, lock, workflow and configuration.
MIRROR_PRIOR = '504c8f68ea805eeceef6c71f23dd9d9a3e0d9208'
MIRROR_APPROVED = 'e7ab19d5a1f70d86a5dab4af3a42b4da4138b4c3'
MIRROR_REV = '3058e76b882f98f59de30864b0d7be0106aa0d61'
MIRROR_PREVIOUS = '7e3ba800ead5391be64aeac3a17f73629301387b'
MIRROR_ROOT = 'https://gitlab.com/hagezi/mirror/-/raw/'
MIRROR_DATA = 'dns-blocklists/wildcard/light-onlydomains.txt'
MIRROR_PROJECT = 'hagezi/dns-blocklists'
# Independently observed on all three immutable/live endpoints by Verify 52977904029,
# artifact 18335900107 (SHA-256 d095c51c...); lock the entire dependency document.
MIRROR_GRAPH_SHA = '6ceec9debfb4319a703ffd2c9466517d20925f28d47cd3c6e8c62bfd7cff8656'
MIRROR_PROJECTS = 'sources/compat/source-projects.json'
MIRROR_COMPAT_LICENSE = 'sources/compat/licenses/hagezi-dns-blocklists.txt'
MIRROR_BULK_LICENSE = 'sources/bulk/LICENSE.hagezi'
MIRROR_PATHS = BULK_PATHS | {MIRROR_PROJECTS, MIRROR_COMPAT_LICENSE, MIRROR_BULK_LICENSE}
MIRROR_APPROVED_DIFF = MIRROR_PATHS | {
    'build/bulk.py','build/bulk_watch.py','build/compat.py','build/compat_watch.py',
    'build/source_gate.py','docs/SOURCE-GATE.md','overrides/evidence.json',
    'tests/architecture.py','tests/bulk.py'}
MIRROR_PROOF_DIFF = {'build/source_gate.py','tests/architecture.py','docs/SOURCE-GATE.md'}

def mirror_tree(old, current, prior, paths):
    """No other tracked change may piggyback on this exact migration."""
    if prior != MIRROR_PRIOR or old != BULK_GRAPH or set(paths) != MIRROR_PATHS:
        return False
    try:
        ensure_commit(MIRROR_APPROVED)
        def modified_paths(before, after):
            fields = subprocess.check_output(['git','diff','--name-status','-z','--no-renames',before,after,'--']).decode().split('\0')
            if fields.pop() != '' or len(fields)%2 or any(v!='M' for v in fields[::2]):
                raise ValueError('non-modification in reviewed tree')
            paths=set(fields[1::2])
            for path in paths:
                if any(not git('ls-tree',ref,'--',path).startswith('100644 blob ') for ref in (before,after)):
                    raise ValueError('unexpected mode or non-blob')
            return paths
        if modified_paths(old,MIRROR_APPROVED) != MIRROR_APPROVED_DIFF:
            return False
        if modified_paths(MIRROR_APPROVED,current) != MIRROR_PROOF_DIFF:
            return False
        # The committed tree, not a mutable working copy, is the proof input.
        if git('status','--porcelain','--untracked-files=all'):
            return False
        return True
    except (subprocess.CalledProcessError,ValueError,OSError,UnicodeError):
        return False

def mirror_evidence(old, fetch=None):
    """Prove the approved bytes, unique alias, authority and dependency document.
    Strict get refuses redirects; only constructed official URLs are requested.
    Failure is never a positive proof and must block the changed bulk family.
    """
    import gzip,hashlib,sys
    from verify import get
    root=str(Path(__file__).resolve().parent.parent)
    if root not in sys.path:sys.path.insert(0,root)
    from build.bulk import load as load_bulk, parse as parse_bulk
    from build.compat import load as load_compat, semantic
    fetch=fetch or get
    def require(ok, message):
        if not ok:raise ValueError(message)
    def sha(b):return hashlib.sha256(b).hexdigest()
    def previous(path):return subprocess.check_output(['git','show',old+':'+path])
    bulk,raw,license,values=load_bulk()
    reg,projects,_=load_compat()
    a=reg[BULK_ALIAS];p=projects[MIRROR_PROJECT]
    oldreg=json.loads(previous(COMPAT_LOCK));oldprojects=json.loads(previous(MIRROR_PROJECTS))
    require(len(reg)==len(oldreg)==87 and set(reg)==set(oldreg)
            and [k for k in reg if reg[k]!=oldreg[k]]==[BULK_ALIAS],'other compatibility lock changed')
    require(len(projects)==len(oldprojects)==8 and set(projects)==set(oldprojects)
            and [k for k in projects if projects[k]!=oldprojects[k]]==[MIRROR_PROJECT],'other project changed')
    require([k for k,r in reg.items() if r['project']==MIRROR_PROJECT or r['reusePath']=='Surge/domain/ads-hagezi-light.list']==[BULK_ALIAS],
            'alias is not unique')
    require(a['reusePath']==a['outputPath']=='Surge/domain/ads-hagezi-light.list'
            and a['ruleType']=='DOMAIN-SET' and a['pinnedExact'] is True
            and a['selectorSha256']==sha(('\n'.join(values)+'\n').encode())
            and a['semanticSha256']==semantic([('DOMAIN',v,()) for v in values])
            and a['types']=={'DOMAIN-SET':len(values)},'alias semantic mismatch')
    oldlock=json.loads(previous(BULK_LOCK))
    oldraw=gzip.decompress(previous(BULK_DATA));oldvalues,oldversion=parse_bulk(oldraw)
    require(sha(oldraw)==oldlock['sha256'] and len(oldvalues)==oldlock['count']==92861
            and oldversion==oldlock['version'],'published bulk mismatch')
    require(bulk['commit']==MIRROR_REV and bulk['count']==102122
            and bulk['sha256']=='36fa5d7384b476006357b389f792a83980fbb27c1e406256f3c30249c65c4e1c'
            and bulk['licenseSha256']=='db36d9fe22b7086e1a6a379a0e6be023e58c7dbae82a626fd79b42913bf7a3c6'
            and p['documentationSha256']=='fb6f01e102b98225f5bc2c931a2c0d1b20242315ee69486876b184b744667cd2',
            'approved migration bytes changed')
    oldlicense=previous(MIRROR_BULK_LICENSE)
    require(sha(oldlicense)==oldlock['licenseSha256'] and oldlicense==previous(MIRROR_COMPAT_LICENSE)
            and oldlicense.count(b'<year>  <name of author>')==2
            and oldlicense.replace(b'<year>  <name of author>',b'2026  Gerd')==license
            and license==Path(MIRROR_COMPAT_LICENSE).read_bytes(),'GPL terms or notice changed')
    fixed=MIRROR_ROOT+MIRROR_REV+'/'
    live=MIRROR_ROOT+'main/'
    require(p['dependencies']==['https://gitlab.com/hagezi/mirror/-/blob/'+MIRROR_REV+'/sources.md']
            and p['repository']=='https://gitlab.com/hagezi/mirror'
            and p['documentation']==fixed+'README.md' and p['documentationLiveUrl']==live+'README.md'
            and (bulk['sourceUrl'],bulk['liveUrl'],bulk['licenseSourceUrl'],bulk['licenseUrl'])==
                (fixed+MIRROR_DATA,live+MIRROR_DATA,fixed+'LICENSE',live+'LICENSE'),'source graph mismatch')
    require(not set(values)&set(Path('overrides/protect.txt').read_text().splitlines()),'protected domain')
    geo=json.loads(Path('sources/compat/geox-primary.json').read_bytes())
    require(BULK_ALIAS not in geo['geosite']['comparison'] and BULK_ALIAS not in geo['geoip']['entries']
            and not any(reg[k]['project']==MIRROR_PROJECT for k in set(geo['geosite']['comparison'])|set(geo['geoip']['entries'])),
            'GeoX consumes migrated input')
    requests={fixed+MIRROR_DATA:bulk['sha256'],live+MIRROR_DATA:bulk['sha256'],
              fixed+'LICENSE':bulk['licenseSha256'],live+'LICENSE':bulk['licenseSha256'],
              fixed+'README.md':p['documentationSha256'],live+'README.md':p['documentationSha256'],
              fixed+'sources.md':MIRROR_GRAPH_SHA,live+'sources.md':MIRROR_GRAPH_SHA,
              MIRROR_ROOT+MIRROR_PREVIOUS+'/sources.md':MIRROR_GRAPH_SHA}
    hashes=mirror_online(requests,fixed,live,fetch)
    return dict(approved=MIRROR_APPROVED,priorSource=old,alias=BULK_ALIAS,project=MIRROR_PROJECT,
                hashes=hashes,otherCompat=86,projects=8,
                geoSite=len(geo['geosite']['comparison']),geoIp=len(geo['geoip']['entries']),
                added=len(set(values)-set(oldvalues)),removed=len(set(oldvalues)-set(values)))

def mirror_online(requests,fixed,live,fetch):
    import hashlib
    from concurrent.futures import ThreadPoolExecutor
    def require(ok,message):
        if not ok:raise ValueError(message)
    def sha(data):return hashlib.sha256(data).hexdigest()
    def retrieve(url):
        data=fetch(url)
        require(isinstance(data,bytes) and bool(data),'missing mirror evidence')
        actual=sha(data)
        require(actual==requests[url],'mirror digest mismatch: '+url)
        return url,data,actual
    with ThreadPoolExecutor(4) as pool:results=list(pool.map(retrieve,requests))
    bytes_by_url={url:data for url,data,_ in results}
    readme=bytes_by_url[fixed+'README.md'].decode('utf-8').casefold()
    require('github' in readme and 'suspend' in readme and re.search(r'https://gitlab\.com/hagezi/mirror(?=[/\s)\]>)#]|$)',readme),
            'official migration notice missing')
    require(bytes_by_url[fixed+'sources.md']==bytes_by_url[live+'sources.md']==bytes_by_url[MIRROR_ROOT+MIRROR_PREVIOUS+'/sources.md'],
            'source dependency document changed')
    return {url:actual for url,_,actual in results}


def mirror_retention(row):
    """Only classified drift on an unchanged, known lock may be retained."""
    name=row['source']
    if name=='compat':
        lock=json.loads(Path(COMPAT_LOCK).read_bytes())
        expected={k:r['sha256'] for k,r in lock.items() if k!=BULK_ALIAS}
        codes={'change','byte-change','large-change','scope-change'}
    else:
        geo=json.loads(Path('sources/compat/geox-primary.json').read_bytes())
        expected={k:r['selectorSha256'] for k,r in geo['geosite']['comparison'].items()}
        expected.update({k:r['sha256'] for k,r in geo['geoip']['entries'].items()})
        codes={'scope-change'}
    for s in row.get('signals',[]):
        d=s.get('details',{})
        if (s['kind']!='drift' or s.get('code') not in codes or s['item'] not in expected
                or d.get('before')!=expected[s['item']] or not re.fullmatch('[a-f0-9]{64}',str(d.get('after','')))
                or d['before']==d['after']):
            return False
    return True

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
    migration=None
    migration_error=None
    if mirror_tree(old,current,prior,paths):
        try:
            migration=mirror_evidence(old)
        except Exception as exc:
            migration_error=type(exc).__name__+': '+str(exc)[:240]
    if migration:
        changed={'bulk'}
    elif independent:
        changed = {'network'}
    elif bulk_independent:
        changed = {'bulk'}
    context=dict(dependencyProof=MIRROR_APPROVED if migration else GRAPH if independent else BULK_GRAPH if bulk_independent else None,
                 priorStable=prior,priorSource=old,candidateSource=current,
                 changedPaths=paths,changedFamilies=sorted(changed))
    if migration:context['migrationProof']=migration
    if migration_error:context['migrationProofError']=migration_error
    return context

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
        name=row['source']
        if context.get('migrationProofError') and name=='bulk':
            state,reason='block','approved mirror evidence failed'
        if context.get('migrationProof'):
            if any(s.get('code','unknown')=='unknown' for s in row.get('signals',[])):
                state,reason='block','unclassified signal during mirror migration'
            if name in ('compat','geox') and state=='retain' and not mirror_retention(row):
                state,reason='block','unproven unchanged-source drift during mirror migration'
            if name=='bulk':
                required={('hagezi','data'),('hagezi','availability')} | {
                    (item,area) for item in ('hagezi/pin','hagezi/license','hagezi/license-pin')
                    for area in ('authority','availability')}
                if not required <= {tuple(x) for x in row.get('confirmed',[])}:
                    state,reason='block','changed bulk strict observer proof missing'
            if name=='compat':
                required={(BULK_ALIAS,'data'),(BULK_ALIAS,'availability'),
                          (MIRROR_PROJECT+'/documentation','authority'),(MIRROR_PROJECT+'/license','authority')}
                if not required <= {tuple(x) for x in row.get('confirmed',[])}:
                    state,reason='block','migrated alias or authority observation missing'
        result[name]=dict(state=state,reason=reason)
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
