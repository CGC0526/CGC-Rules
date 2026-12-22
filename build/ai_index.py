"""Compact machine-readable discovery index derived from the same reviewed build."""
from collections import defaultdict
import unicodedata

CLIENTS = ('Surge', 'Loon', 'Stash', 'Shadowrocket', 'mihomo')
RAW = 'https://raw.githubusercontent.com/CGC0526/CGC-Rules/'

def normalized(value):
    return unicodedata.normalize('NFKC', value).casefold().strip()

def special(id_):
    return (id_ in {'httpdns', 'pcdn', 'lan', 'basic', 'enhanced', 'privacy', 'ad-extended', 'dns-bogus-ip'}
            or id_ == 'ads' or id_.startswith(('ads-', 'tracking-')) or id_ == 'tracking')

def make_index(version, info, catalog, files, evidence, lock, taxonomy):
    forms = defaultdict(lambda: defaultdict(dict))
    for path, meta in files.items():
        if 'client' in meta:
            forms[meta['id']][meta['client']][meta['format']] = path
    entries, lookup = {}, defaultdict(set)
    details = defaultdict(dict)
    domains = {'DOMAIN':{}, 'DOMAIN-SUFFIX':{}, 'IP-CIDR':{}, 'IP-CIDR6':{}}
    labels = {k:d['aliases'][0] for k,d in info.items() if 'members' in d}
    assert set(taxonomy['categoryOrder']) == set(labels)
    assert set(taxonomy['categoryOverrides']) <= set(info)
    assert set(taxonomy['reviewOverrides']) <= set(info)
    assert set(taxonomy['reviewCategories']) <= set(labels)
    assert set(taxonomy.get('aggregateReviewOverrides',{})) <= set(labels)
    classification = {}
    for k,d in info.items():
        if 'members' in d:
            continue
        profile = d['profile']
        groups = profile['parents']
        alternatives = [dict(id=g,label=labels[g]) for g in taxonomy['categoryOrder'] if g in groups]
        primary = taxonomy['categoryOverrides'].get(k) or (alternatives[0] if alternatives else None)
        assert primary is not None, ('missing classification',k)
        reasons = set(taxonomy['reviewOverrides'].get(k,[]))
        reasons.update(taxonomy['reviewCategories'][g] for g in groups if g in taxonomy['reviewCategories'])
        if d.get('portalProof',{}).get('endpoints'):
            reasons.remove('website-entry-only')
            reasons.add('documented-endpoints')
        if special(k):reasons.add('optional-special')
        classification[k] = dict(primary=primary, categories=alternatives or [primary],
                                 reviewReasons=sorted(reasons),
                                 role=profile['role'] if profile['role']!='服务' else primary['label'],
                                 roleEvidence='explicit' if profile['role']!='服务' or k in taxonomy['categoryOverrides'] else 'aggregate-category')
    for k, d in info.items():
        rows = catalog[k]
        members = d.get('members')
        profile = d.get('profile')
        options = forms[k]
        recommended = {}
        for client in CLIENTS:
            fmt = ('domain' if client == 'Surge' and 'ip' not in options[client]
                   else 'classical' if client in ('Stash', 'mihomo') else 'combined')
            recommended[client] = fmt
            assert fmt in options[client], (k, client, fmt)
        if members is None:
            meta = classification[k]
        else:
            meta = dict(primary=dict(id=k,label=labels[k]), categories=[dict(id=k,label=labels[k])],
                        reviewReasons=sorted({r for x in members for r in classification[x]['reviewReasons']} | ({'optional-special'} if special(k) else set()) | set(taxonomy.get('aggregateReviewOverrides',{}).get(k,[]))),
                        role='聚合订阅',roleEvidence='aggregate-membership')
        entry = dict(kind='aggregate' if members is not None else 'special' if special(k) else 'service',
                     aliases=d['aliases'], count=d['count'], recommended=recommended,
                     formats=dict(options), requiresReview=bool(meta['reviewReasons']),
                     device='unverified', classification=meta)
        if 'portalProof' in d:
            entry['portalProof']=d['portalProof']
        if profile is not None:
            entry.update(groups=profile['parents'], role=meta['role'], related=profile['related'],
                         priority=profile['priority'], before=sorted({x[0] for x in profile['before']}),
                         source=profile['sources'], evidence=profile['evidence'], scope=profile['scope'],
                         business=profile['business'], matches=rows,
                         overlapDetails=profile['before'],
                         coverageBoundary=dict(shape=('single-exact' if rows[0][0]=='DOMAIN' else 'single-suffix' if rows[0][0]=='DOMAIN-SUFFIX' else 'single-network') if len(rows)==1 else 'multiple-matches',
                           business='unverified', device='unverified',
                           depthReviewSuggested=len(rows)==1 and not special(k),
                           evidence=profile['evidence']))
            references = {}
            for source, source_version in profile['sources'].items():
                if source.startswith('@'):
                    references[source] = [u for u in evidence.get(source, []) if u.startswith('https://')]
                elif source == 'telegram.txt':
                    references[source] = [lock['telegram']]
                else:
                    references[source] = [f"https://github.com/{lock['project']}/blob/{source_version}/data/{source}"]
            entry['sourceReferences'] = references
        else:
            entry['members'] = members
            entry['coverageBoundary'] = dict(shape='aggregate', business='unverified', device='unverified', depthReviewSuggested=any(len(catalog[x])==1 and not special(x) for x in members))
        if members is None:
            for typ,value in rows:
                old=domains[typ].get(value)
                if old is None:
                    domains[typ][value]=k
                else:
                    domains[typ][value]=sorted([*([old] if isinstance(old,str) else old),k])
        bucket = k[0] if k[0].isalnum() else 'other'
        details[bucket][k] = entry
        for name in [k,*d['aliases']]:
            lookup[normalized(name)].add(k)
        entries[k] = dict(kind=entry['kind'],aliases=d['aliases'],count=entry['count'],
                          detail=f'ai/details/{bucket}.json', groups=entry.get('groups',[]),
                          requiresReview=entry['requiresReview'], primaryCategory=meta['primary']['id'],
                          reviewReasons=meta['reviewReasons'])
    index = dict(schema=1, releaseVersion=version, rawBase=RAW,
                refResolution=dict(stable='stable',
                    fixed='Resolve stable to its verified product commit; validate the manifest and index digest. Never use manifest.source as Fixed.',
                    urlTemplate='{rawBase}{ref}/{path}', manifest='manifest.json',
                    provenance='provenance.json', domains='ai/domains.json'),
                selection=dict(exactIdFirst=False, ambiguousAlias='return all; ask or disambiguate by service',
                    defaultFormat='Choose one recommended format per service/client; alternatives are not additional rules.',
                    ordering='Individual priority asc; aggregates only for identical intended policy; do not automatically add related services.',
                    risk='requiresReview is true for special, shared, financial and policy-sensitive scopes; inspect reviewReasons and do not add these automatically. An aggregate inherits member risks.',
                    device='unverified means no device acceptance; do not assert full business coverage or invent policy.'),
                categories={**labels, **{v['id']:v['label'] for v in taxonomy['categoryOverrides'].values()}},
                ids=entries, aliases={k:sorted(v) for k,v in sorted(lookup.items())})

    result={'ai/catalog.json':index, 'ai/domains.json':dict(schema=1,releaseVersion=version,matches=domains)}
    result.update({f'ai/details/{k}.json':dict(schema=1,releaseVersion=version,ids=v) for k,v in details.items()})
    return result
