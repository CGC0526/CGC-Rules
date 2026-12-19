"""Compact machine-readable discovery index derived from the same reviewed build."""
from collections import defaultdict
import unicodedata

CLIENTS = ('Surge', 'Loon', 'Stash', 'Shadowrocket', 'mihomo')
RAW = 'https://raw.githubusercontent.com/CGC0526/CGC-Rules/'

def normalized(value):
    return unicodedata.normalize('NFKC', value).casefold().strip()

def special(id_):
    return (id_ in {'httpdns', 'pcdn', 'lan', 'basic', 'enhanced', 'privacy', 'ad-extended'}
            or id_ == 'ads' or id_.startswith(('ads-', 'tracking-')) or id_ == 'tracking')

def make_index(version, info, catalog, files, evidence, lock):
    forms = defaultdict(lambda: defaultdict(dict))
    for path, meta in files.items():
        if 'client' in meta:
            forms[meta['id']][meta['client']][meta['format']] = path
    entries, lookup = {}, defaultdict(set)
    details = defaultdict(dict)
    domains = {'DOMAIN':{}, 'DOMAIN-SUFFIX':{}, 'IP-CIDR':{}, 'IP-CIDR6':{}}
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
        entry = dict(kind='aggregate' if members is not None else 'special' if special(k) else 'service',
                     aliases=d['aliases'], count=d['count'], recommended=recommended,
                     formats=dict(options), requiresReview=any(special(x) for x in (members or [k])),
                     device='unverified')
        if profile is not None:
            entry.update(groups=profile['parents'], role=profile['role'], related=profile['related'],
                         priority=profile['priority'], before=sorted({x[0] for x in profile['before']}),
                         source=profile['sources'], evidence=profile['evidence'], scope=profile['scope'],
                         business=profile['business'], matches=rows,
                         overlapDetails=profile['before'])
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
        if members is None:
            for typ,value in rows:
                domains[typ][value]=k
        bucket = k[0] if k[0].isalnum() else 'other'
        details[bucket][k] = entry
        for name in [k,*d['aliases']]:
            lookup[normalized(name)].add(k)
        entries[k] = dict(kind=entry['kind'],aliases=d['aliases'],count=entry['count'],
                          detail=f'ai/details/{bucket}.json', groups=entry.get('groups',[]),
                          requiresReview=entry['requiresReview'])
    index = dict(schema=1, releaseVersion=version, rawBase=RAW,
                refResolution=dict(stable='stable',
                    fixed='Resolve stable to its verified product commit; validate the manifest and index digest. Never use manifest.source as Fixed.',
                    urlTemplate='{rawBase}{ref}/{path}', manifest='manifest.json',
                    provenance='provenance.json', domains='ai/domains.json'),
                selection=dict(exactIdFirst=True, ambiguousAlias='return all; ask or disambiguate by service',
                    defaultFormat='Choose one recommended format per service/client; alternatives are not additional rules.',
                    ordering='Individual priority asc; aggregates only for identical intended policy; do not automatically add related services.',
                    risk='Optional special sets require explicit review; shared infrastructure may match other products.',
                    device='unverified means no device acceptance; do not assert full business coverage or invent policy.'),
                ids=entries, aliases={k:sorted(v) for k,v in sorted(lookup.items())})

    result={'ai/catalog.json':index, 'ai/domains.json':dict(schema=1,releaseVersion=version,matches=domains)}
    result.update({f'ai/details/{k}.json':dict(schema=1,releaseVersion=version,ids=v) for k,v in details.items()})
    return result
