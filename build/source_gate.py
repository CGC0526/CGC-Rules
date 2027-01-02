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
        if any('authority' in lock(ref,BULK_LOCK) for ref in (old,current)):
            return False
        return bulk_rotation(lock(old,BULK_LOCK),lock(current,BULK_LOCK),
                             lock(old,COMPAT_LOCK),lock(current,COMPAT_LOCK),
                             unpack(old),unpack(current),protect)
    except (subprocess.CalledProcessError,ValueError,KeyError,TypeError,OSError,EOFError,UnicodeError):
        return False

# Initial restoration is anchored to the reviewed #71 graph; subsequent
# rotations use the published dual-source lock, never a daily upstream SHA.
DUAL_GRAPH = 'f3454e87b3a5bebbba5762864f6b38a1220832e9'
DUAL_PRIOR = '504c8f68ea805eeceef6c71f23dd9d9a3e0d9208'
DUAL_PROJECTS = 'sources/compat/source-projects.json'
DUAL_PROJECT = 'hagezi/dns-blocklists'
DUAL_PATHS = BULK_PATHS | {DUAL_PROJECTS}
DUAL_LICENSES = {'sources/compat/licenses/hagezi-dns-blocklists.txt','sources/bulk/LICENSE.hagezi'}
DUAL_CODE = {'build/bulk.py','build/bulk_watch.py','build/compat.py','build/source_gate.py',
             'build/hagezi.py','tests/architecture.py','tests/bulk.py','docs/SOURCE-GATE.md'}
# One reviewed, versioned joint tree: #73's source rotation plus all of
# #74's approved coverage. No generic exception for business or metadata paths.
JOINT_ROTATION = '463ea1a7d7ef500dc1d2c35397fe1d6c72893043'
JOINT_MAIN = '1fb5e0765d1998e7e0eedc35a5e50395ec3a47d5'
JOINT_BASE_TREE = 'eb90d686619ed3542bfe6218886e717cd7bc36c9'
# The zero-source-change draft is retained as the control. The alternate
# draft uses exactly ONE separately captured immutable synchronized rotation.
JOINT_REFRESH_FROM = '871465cd03f2c0400ab0ecfae8adb5030b0257a4'
JOINT_REFRESH_TREE = 'c1ded9ac950da6c1df122ef1f0135d26bac834cd'
JOINT_REFRESH_PIN = ('22d13df35cf650f947a26eeb7ffd62a26185a2d1',
                     'daf416dead027bb77ae8a6a00e335a9eef149ec0',
                     '0e89f0fec88b6e0a34922261082df2f1dc09d9a52b76f2d78933392e6f77cd3d')
JOINT_TREE_SHA256 = 'ece9254c9c50dcc6bac29777f7afaceb3b080798f36c71db0a9ff2e36d95179d'
JOINT_VERSION = ('5.0.2','5.0.3')
JOINT_PROOF_PATHS = {'build/source_gate.py','tests/architecture.py',
                     'tests/joint_rotation.py','docs/SOURCE-GATE.md','VERSION'}

DUAL_PREVIOUS_DIFF = DUAL_PATHS | DUAL_LICENSES | {
    'build/bulk.py','build/bulk_watch.py','build/compat.py','build/compat_watch.py',
    'build/source_gate.py','docs/SOURCE-GATE.md','overrides/evidence.json',
    'tests/architecture.py','tests/bulk.py'}

def joint_tree_digest(ref):
    """Bind every leaf's path, mode, type and blob, including this proof.

    The sole self-reference is normalized to 64 ASCII zeroes before hashing
    the source_gate.py blob. No other byte or path is excluded. A merge commit
    with the same tree has the same digest; an altered tree does not.
    """
    import hashlib
    listing=subprocess.check_output(['git','ls-tree','-r','-z','--full-tree',ref])
    rows=listing.split(b'\0')
    if rows.pop()!=b'':raise ValueError('invalid joint tree listing')
    matches=[i for i,line in enumerate(rows) if line.endswith(b'\tbuild/source_gate.py')]
    if len(matches)!=1:raise ValueError('missing joint proof implementation')
    i=matches[0]
    if not re.fullmatch(rb'100644 blob [a-f0-9]{40}\tbuild/source_gate.py',rows[i]):
        raise ValueError('invalid joint proof mode')
    raw=subprocess.check_output(['git','show',ref+':build/source_gate.py'])
    normalized,n=re.subn(rb"(?m)^JOINT_TREE_SHA256 = '[a-f0-9]{64}'$",
                        b"JOINT_TREE_SHA256 = '"+b'0'*64+b"'",raw)
    if n!=1:raise ValueError('ambiguous joint tree fingerprint')
    oid=subprocess.check_output(['git','hash-object','--stdin'],input=normalized).strip()
    rows[i]=b'100644 blob '+oid+b'\tbuild/source_gate.py'
    return hashlib.sha256(b'\0'.join(rows)+b'\0').hexdigest()


def joint_tree(current, modified, versions):
    """Exact one-time v5.0.3 composition, independently reviewed in CI.

    A fingerprint is a binding to reviewed bytes, not proof of source health.
    The original #73 graph check and dual_structure's raw lock/alias checks
    remain mandatory. Online authority and drift decisions are unchanged.
    """
    if versions!=JOINT_VERSION:return False
    try:
        if joint_tree_digest(current)!=JOINT_TREE_SHA256:return False
    except (subprocess.CalledProcessError,ValueError,OSError):
        return False
    for ref in (JOINT_ROTATION,JOINT_MAIN,JOINT_REFRESH_FROM):
        ensure_commit(ref)
    if git('rev-parse',JOINT_MAIN+'^{tree}')!=JOINT_BASE_TREE:
        return False
    if modified(DUAL_GRAPH,JOINT_ROTATION,{'build/hagezi.py'})!=DUAL_PATHS|DUAL_LICENSES|DUAL_CODE:
        return False
    if git('diff','--no-renames','--name-only',JOINT_ROTATION,JOINT_MAIN,'--','sources','LICENSE'):
        return False
    # The previous draft is an immutable control, not an approval. This
    # separately reviewed alternate tree permits precisely the four observed
    # source blobs plus proof/test/documentation, never arbitrary rotations.
    if git('rev-parse',JOINT_REFRESH_FROM+'^{tree}')!=JOINT_REFRESH_TREE:
        return False
    if modified(JOINT_REFRESH_FROM,current)!=DUAL_PATHS|{'build/source_gate.py','tests/joint_rotation.py','docs/SOURCE-GATE.md'}:
        return False
    row=json.loads(git('show',current+':'+BULK_LOCK))
    if (row['commit'],row['authority']['mirror']['commit'],row['sha256'])!=JOINT_REFRESH_PIN:
        return False
    return modified(JOINT_MAIN,current,{'tests/joint_rotation.py'})==JOINT_PROOF_PATHS|DUAL_PATHS


def dual_tree(old,current,prior,paths,initial):
    """Only the authorized transition or a data-only rotation of a published dual lock."""
    if set(paths)!=DUAL_PATHS:
        return False
    try:
        ensure_commit(DUAL_GRAPH)
        def modified(before,after,allow_new=()):
            fields=subprocess.check_output(['git','diff','--name-status','-z','--no-renames',before,after,'--']).decode().split('\0')
            if fields.pop()!='' or len(fields)%2:raise ValueError('invalid tree difference')
            for mode,path in zip(fields[::2],fields[1::2]):
                if mode=='A' and path in allow_new:
                    refs=(after,)
                elif mode=='M':
                    refs=(before,after)
                else:raise ValueError('unexpected path operation')
                if any(not git('ls-tree',ref,'--',path).startswith('100644 blob ') for ref in refs):
                    raise ValueError('unexpected mode or non-blob')
            return set(fields[1::2])
        if git('status','--porcelain','--untracked-files=all'):return False
        # A separately authorized patch release may carry only its VERSION
        # increment. This is not publication approval and never alters gates.
        oldver,newver=(git('show',ref+':VERSION') for ref in (old,current))
        version_paths=set()
        if oldver!=newver:
            if not all(re.fullmatch(r'5\.0\.\d+',v) for v in (oldver,newver)) or int(newver.split('.')[-1])!=int(oldver.split('.')[-1])+1:
                return False
            version_paths={'VERSION'}
        if initial:
            if old!=BULK_GRAPH or prior!=DUAL_PRIOR:return False
            if modified(old,DUAL_GRAPH)!=DUAL_PREVIOUS_DIFF:return False
            if (oldver,newver)==JOINT_VERSION and joint_tree(current,modified,(oldver,newver)):
                return True
            if modified(DUAL_GRAPH,current,{'build/hagezi.py'})!=DUAL_PATHS|DUAL_LICENSES|DUAL_CODE|version_paths:return False
        else:
            import rotation_anchor
            rotation_anchor.check(old,current,prior,DUAL_PATHS)
            if prior != rotation_anchor.PRODUCT and modified(old,current)!=DUAL_PATHS|version_paths:
                return False
        return True
    except (subprocess.CalledProcessError,ValueError,OSError,UnicodeError):
        return False

def dual_structure(old,current,prior,paths):
    """Committed dependency evidence only. Online observations remain strict and separate."""
    import gzip,hashlib,io,sys
    root=str(Path(__file__).resolve().parent.parent)
    if root not in sys.path:sys.path.insert(0,root)
    from build.hagezi import validate_lock,validate_alias,require
    def raw(ref,path):return subprocess.check_output(['git','show',ref+':'+path])
    def unique(pairs):
        require(len(dict(pairs))==len(pairs),'duplicate lock key')
        return dict(pairs)
    def read(ref,path):return json.loads(raw(ref,path),object_pairs_hook=unique)
    def unpack(ref):
        with gzip.GzipFile(fileobj=io.BytesIO(raw(ref,BULK_DATA))) as f:val=f.read(8_000_001)
        require(len(val)<=8_000_000,'bulk size');return val
    def sha(b):return hashlib.sha256(b).hexdigest()
    previous,row=read(old,BULK_LOCK),read(current,BULK_LOCK)
    initial='authority' not in previous
    require(dual_tree(old,current,prior,paths,initial),'unreviewed dual-source dependency tree')
    validate_lock(row)
    if not initial:validate_lock(previous)
    oldreg,reg=read(old,COMPAT_LOCK),read(current,COMPAT_LOCK)
    oldprojects,projects=read(old,DUAL_PROJECTS),read(current,DUAL_PROJECTS)
    require(len(reg)==len(oldreg)==87 and set(reg)==set(oldreg)
            and [k for k in reg if reg[k]!=oldreg[k]]==[BULK_ALIAS],'other compatibility lock changed')
    require(len(projects)==len(oldprojects)==8 and set(projects)==set(oldprojects)
            and [k for k in projects if projects[k]!=oldprojects[k]]==[DUAL_PROJECT],'other project changed')
    a=reg[BULK_ALIAS]; p=projects[DUAL_PROJECT]
    validate_alias(row,a,p)
    if not initial:validate_alias(previous,oldreg[BULK_ALIAS],oldprojects[DUAL_PROJECT])
    require([k for k,r in reg.items() if r['project']==DUAL_PROJECT or r['reusePath']=='Surge/domain/ads-hagezi-light.list']==[BULK_ALIAS],'non-unique alias')
    project_fields={'refs','documentation','documentationSha256','licenseSourceUrl','dependencies'}
    require({k:v for k,v in p.items() if k not in project_fields}==
            {k:v for k,v in oldprojects[DUAL_PROJECT].items() if k not in project_fields},'project identity or license changed')
    oldraw,newraw=unpack(old),unpack(current)
    protect=set(raw(current,'overrides/protect.txt').decode().splitlines())
    def canonical(r):return {k:v for k,v in r.items() if k not in ('authority','transport')}
    require(bulk_rotation(canonical(previous),canonical(row),oldreg,reg,oldraw,newraw,protect),'bulk/alias semantic rotation mismatch')
    for path in DUAL_LICENSES:
        require(raw(old,path)==raw(current,path) and sha(raw(current,path))==row['licenseSha256'],'canonical GPL bytes changed')
    geo=read(current,'sources/compat/geox-primary.json')
    keys=set(geo['geosite']['comparison'])|set(geo['geoip']['entries'])
    require(BULK_ALIAS not in keys and not any(reg[k]['project']==DUAL_PROJECT for k in keys),'GeoX consumes HaGeZi')
    proof=dict(graph=DUAL_GRAPH,priorSource=old,primary=row['commit'],mirror=row['authority']['mirror']['commit'],
                alias=BULK_ALIAS,otherCompat=86,projects=8,geoSite=len(geo['geosite']['comparison']),
                geoIp=len(geo['geoip']['entries']),authority=row['authority'],dataSha256=row['sha256'])
    if initial and (git('show',old+':VERSION'),git('show',current+':VERSION'))==JOINT_VERSION:
        try:
            if joint_tree_digest(current)==JOINT_TREE_SHA256:
                proof['jointProof']=dict(rotation=JOINT_ROTATION,main=JOINT_MAIN,baseTree=JOINT_BASE_TREE,
                                         treeSha256=JOINT_TREE_SHA256,version=JOINT_VERSION[1],
                                         control=JOINT_REFRESH_FROM,refreshPin=list(JOINT_REFRESH_PIN))
        except (subprocess.CalledProcessError,ValueError,OSError):
            pass  # Existing non-joint proof remains valid, never grants joint scope.
    if not initial:
        proof['graph'] = old
        proof['publishedAnchor'] = dict(product=prior,source=old)
    return proof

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
    dual=None
    dual_error=None
    # Only attempt isolation for a changed dual-source bulk. A failed proof
    # leaves the ordinary joint gate in force; it is not authority evidence.
    if BULK_LOCK in paths or BULK_DATA in paths:
        try:
            if ('authority' in json.loads(git('show',old+':'+BULK_LOCK))
                    or 'authority' in json.loads(git('show',current+':'+BULK_LOCK))):
                dual=dual_structure(old,current,prior,paths)
        except Exception as exc:
            dual_error=type(exc).__name__+': '+str(exc)[:240]
    if dual:
        changed={'bulk'}
    elif independent:
        changed = {'network'}
    elif bulk_independent:
        changed = {'bulk'}
    context=dict(dependencyProof=old if dual and dual.get("publishedAnchor") else DUAL_GRAPH if dual else GRAPH if independent else BULK_GRAPH if bulk_independent else None,
                 priorStable=prior,priorSource=old,candidateSource=current,
                 changedPaths=paths,changedFamilies=sorted(changed))
    if dual:context['dualSourceProof']=dual
    if dual_error:context['dualSourceProofError']=dual_error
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
        if context.get('dualSourceProofError') and name=='bulk':
            state,reason='block','dual-source dependency proof failed'
        if context.get('dualSourceProof'):
            if any(s.get('code','unknown')=='unknown' for s in row.get('signals',[])):
                state,reason='block','unclassified signal during dual-source rotation'
            if name in ('compat','geox') and state=='retain' and not mirror_retention(row):
                state,reason='block','unproven unchanged-source drift during dual-source rotation'
            if name=='bulk':
                from build.hagezi import FIXED_ITEMS,LIVE_ITEMS
                required={('hagezi','data'),('hagezi','availability')} | {
                    (item,area) for item in FIXED_ITEMS+LIVE_ITEMS
                    for area in ('authority','availability')}
                if not required <= {tuple(x) for x in row.get('confirmed',[])}:
                    state,reason='block','changed bulk strict observer proof missing'
            if name=='compat':
                required={(BULK_ALIAS,'data'),(BULK_ALIAS,'availability'),
                          (DUAL_PROJECT+'/documentation','authority'),(DUAL_PROJECT+'/license','authority')}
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
