"""HaGeZi official dual-source evidence. No automatic failover or adoption."""
import hashlib
import json
import re
from concurrent.futures import ThreadPoolExecutor

PROJECT = 'hagezi/dns-blocklists'
ALIAS = 'equivalent-ads-hagezi-light-hagezi'
PRIMARY = 'https://raw.githubusercontent.com/hagezi/dns-blocklists/'
MIRROR = 'https://gitlab.com/hagezi/mirror/-/raw/'
DATA = 'wildcard/light-onlydomains.txt'
MIRROR_DATA = 'dns-blocklists/' + DATA
GH_API = 'https://api.github.com/repos/hagezi/dns-blocklists'
GL_API = 'https://gitlab.com/api/v4/projects/81111619'
# Reviewed mirror conversion policy and complete canonical dependency graph.
# These are authority fingerprints, not daily dataset or document byte pins.
REPLACE = '0ac041cd770e35aaa1d9139dc4c382107951b4635a302b60ed6422e262f11495'
GRAPH = 'befde5af5b093ca3c75c19a577c65e862222abfd5cc07b2b00d3cc748a6a3aa2'
MIRROR_GRAPH = '6ceec9debfb4319a703ffd2c9466517d20925f28d47cd3c6e8c62bfd7cff8656'
README_SEMANTIC = '85402e8e1e24efb7081e018c4dda28861cb9ec00ffcc92e3dc3be5a41f82f8b8'
LICENSE = '3972dc9744f6499f0f9b2dbf76696f2ae7ad8af9b23dde66d6af86c9dfb36986'
MIRROR_LICENSE = 'db36d9fe22b7086e1a6a379a0e6be023e58c7dbae82a626fd79b42913bf7a3c6'
FIXED_ITEMS = ('hagezi/pin','hagezi/license-pin','hagezi/mirror-pin','hagezi/graph')
LIVE_ITEMS = ('hagezi/license','hagezi/mirror-live','hagezi/identity')

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def require(condition, reason):
    if not condition:
        raise ValueError(reason)

def validate_lock(row):
    """Exact schema and official endpoints, no host-prefix or arbitrary URL trust."""
    a = row['authority']
    require(set(a)=={'primary','mirror'} and set(a['primary'])=={'readmeSha256','sourcesSha256'}
            and set(a['mirror'])=={'commit','readmeSha256','sourcesSha256','licenseSha256','replaceSha256'}, 'dual authority schema')
    p,m=a['primary'],a['mirror']
    require(row['project']==PROJECT and row.get('transport','github')=='github'
            and row['id']=='ads-hagezi-light' and row['license']=='GPL-3.0', 'dual producer identity')
    for rev in (row['commit'],m['commit']):
        require(isinstance(rev,str) and re.fullmatch('[a-f0-9]{40}',rev), 'dual immutable revision')
    for d in [*p.values(),*(v for k,v in m.items() if k!='commit')]:
        require(isinstance(d,str) and re.fullmatch('[a-f0-9]{64}',d), 'dual digest')
    require((row['sourceUrl'],row['liveUrl'],row['licenseSourceUrl'],row['licenseUrl'])==
            (PRIMARY+row['commit']+'/'+DATA,PRIMARY+'main/'+DATA,PRIMARY+row['commit']+'/LICENSE',PRIMARY+'main/LICENSE'), 'dual canonical source URL')
    require((p['sourcesSha256'],m['sourcesSha256'],m['replaceSha256'],row['licenseSha256'],m['licenseSha256'])==
            (GRAPH,MIRROR_GRAPH,REPLACE,LICENSE,MIRROR_LICENSE), 'dual authority or dependency change requires separate review')
    return p,m

def validate_alias(row, alias, project):
    p,_=validate_lock(row)
    root=PRIMARY+row['commit']+'/'
    require(alias['project']==PROJECT and alias['ref']=='main' and alias['path']==DATA
            and alias['pinnedExact'] is True and alias['ruleType']=='DOMAIN-SET'
            and alias['reusePath']==alias['outputPath']=='Surge/domain/ads-hagezi-light.list'
            and (alias['liveUrl'],alias['sourceUrl'],alias['sourceRevision'],alias['sha256'],alias['count'])==
                (row['liveUrl'],row['sourceUrl'],row['commit'],row['sha256'],row['count']), 'dual alias mismatch')
    require(project['repository']=='https://github.com/'+PROJECT and project['refs']=={'main':row['commit']}
            and project['dependencies']==['https://github.com/'+PROJECT+'/blob/'+row['commit']+'/sources.md']
            and project['documentation']==root+'README.md' and project['documentationLiveUrl']==PRIMARY+'main/README.md'
            and project['documentationSha256']==p['readmeSha256']
            and project['declaredRepositoryLicense']=='GPL-3.0'
            and (project['licenseLiveUrl'],project['licenseSourceUrl'],project['licenseSha256'])==
                (row['licenseUrl'],row['licenseSourceUrl'],row['licenseSha256']), 'dual project mismatch')

def transform(raw, replacements):
    require(sha(replacements)==REPLACE,'mirror conversion policy changed')
    pairs=[line.split(b' --> ') for line in replacements.splitlines() if line]
    require(len(pairs)==11 and all(len(p)==2 and all(p) for p in pairs),'invalid mirror conversion policy')
    for before,after in pairs:
        raw=raw.replace(before,after)
    return raw

def doc_digest(raw):
    from build.compat_watch import hagezi_statistics
    # Preserve badge URLs and text; allow only blank/outer whitespace and known counters.
    lines=tuple(line.strip() for line in raw.decode('utf-8').splitlines() if line.strip())
    return sha('\n'.join(hagezi_statistics(lines)).encode())

def identity(fetch):
    graw,lraw=fetch(GH_API),fetch(GL_API)
    gh,gl=json.loads(graw),json.loads(lraw)
    print('HaGeZi identity evidence',sha(graw),GH_API,sha(lraw),GL_API)
    require(gh['id']==485261484 and gh['full_name']==PROJECT
            and gh['owner']['id']==104343908 and gh['owner']['login']=='hagezi'
            and gh['default_branch']=='main' and gh['license']['spdx_id']=='GPL-3.0'
            and gh['fork'] is False and gh['archived'] is False, 'GitHub producer identity changed')
    require(gl['id']==81111619 and gl['path_with_namespace']=='hagezi/mirror'
            and gl['namespace']['id']==53554079 and gl['namespace']['path']=='hagezi'
            and gl['namespace']['kind']=='user' and gl['default_branch']=='main'
            and gl['visibility']=='public' and gl['web_url']=='https://gitlab.com/hagezi/mirror'
            and gl.get('archived',False) is False, 'GitLab producer identity changed')

def retrieve(fetch, urls):
    def one(url):
        try:
            raw=fetch(url)
            require(isinstance(raw,bytes) and raw, 'empty/non-byte evidence')
            return url,raw
        except Exception as exc:
            raise ValueError('official endpoint unavailable: '+url+' ('+type(exc).__name__+')') from exc
    with ThreadPoolExecutor(4) as pool:
        result=dict(pool.map(one, urls))
    return result

def verify(row, raw, license, fetch, phase):
    """Fixed proof is immutable; live proof independently compares both endpoints.
    A synchronized new live dataset is returned for normal drift isolation, not adopted.
    """
    p,m=validate_lock(row)
    require(phase in ('fixed','live'),'dual observation phase')
    gh=PRIMARY+(row['commit'] if phase=='fixed' else 'main')+'/'
    gl=MIRROR+(m['commit'] if phase=='fixed' else 'main')+'/'
    urls=[gh+x for x in (DATA,'LICENSE','README.md','sources.md')]+[gl+x for x in (MIRROR_DATA,'LICENSE','README.md','sources.md','replace.txt')]
    data=retrieve(fetch,urls)
    for url,b in data.items():
        print('HaGeZi '+phase+' evidence',sha(b),len(b),url)
    expected={gh+'LICENSE':row['licenseSha256'],gl+'LICENSE':m['licenseSha256'],
              gh+'sources.md':p['sourcesSha256'],gl+'sources.md':m['sourcesSha256'],gl+'replace.txt':m['replaceSha256']}
    if phase=='fixed':
        expected.update({gh+DATA:row['sha256'],gl+MIRROR_DATA:row['sha256'],
                         gh+'README.md':p['readmeSha256'],gl+'README.md':m['readmeSha256']})
    for u,h in expected.items():
        require(sha(data[u])==h,'dual '+phase+' digest mismatch: '+u)
    require(data[gh+DATA]==data[gl+MIRROR_DATA],'primary/mirror live data divergence')
    if phase=='fixed':
        require(data[gh+DATA]==raw,'local bulk differs from immutable sources')
    require(data[gh+'LICENSE']==license and license.count(b'<year>  <name of author>')==2
            and license.replace(b'<year>  <name of author>',b'2026  Gerd')==data[gl+'LICENSE'], 'GPL text/notice differs')
    for doc in ('README.md','sources.md'):
        require(transform(data[gh+doc],data[gl+'replace.txt'])==data[gl+doc],
                'mirror document is not the reviewed byte transformation: '+doc)
    require(doc_digest(data[gh+'README.md'])==README_SEMANTIC,'canonical README authority content changed')
    if phase=='live':
        identity(fetch)
    return data[gh+DATA]
