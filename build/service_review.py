"""Offline review of pinned selectors, ordered overlaps and five output formats."""
import json
import hashlib
from collections import Counter, defaultdict
from pathlib import Path
from coverage_map import CLIENTS, EXACT, SUFFIX, Index, decode_combined


def read(path):
    return json.loads(Path(path).read_bytes())


def verify(root, manifest, key):
    baseline = None
    for client in CLIENTS:
        yaml = client in ('Stash', 'mihomo')
        name = f'{client}/classical/{key}.yaml' if yaml else f'{client}/combined/{key}.list'
        meta = manifest['files'][name]
        raw = (root / name).read_bytes()
        rows = list(decode_combined(raw, yaml))
        if (hashlib.sha256(raw).hexdigest() != meta['sha256'] or
                len(rows) != meta['count'] or len(set(rows)) != len(rows)):
            raise ValueError('file integrity: ' + name)
        if baseline is not None and rows != baseline:
            raise ValueError('ordered cross-client difference: ' + name)
        baseline = rows
    return baseline


def inspect_source(src, selected, lock):
    if src.startswith('@'):
        return {'scope': 'manual-or-network', 'unselected': None}
    path = 'sources/data/' + src
    raw = Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != lock['hashes'][path]:
        raise ValueError(path)
    candidates = set()
    other = Counter()
    for line in raw.decode().splitlines():
        tokens = line.partition('#')[0].split()
        if not tokens:
            continue
        token = tokens[0]
        if ':' in token and not token.startswith(('full:', 'domain:')):
            other[token.partition(':')[0]] += 1
            continue
        kind = EXACT if token.startswith('full:') else SUFFIX
        row = (kind, token.split(':')[-1].lower())
        if selected.classify(row)[0] != 'covered':
            candidates.add((kind, row[1], tuple(tokens[1:])))
    return {'scope':'direct-source-only', 'unselected':sorted(candidates),
            'otherDirectives':dict(other)}


def run():
    root = Path('dist')
    manifest = read(root/'manifest.json')
    lock = read('sources/lock.json')
    queue = read('profiles/review-v4.json')
    if len(queue) != 300 or len(set(queue)) != len(queue):
        raise ValueError('invalid review queue')
    order = read('profiles/order.json')
    data = defaultdict(list)
    for rec in read(root/'provenance.json'):
        data[rec['owner']].append((rec['type'],rec['value']))
    reviewed = {}
    prior = Index()
    total = 0
    for rank, key in enumerate(order):
        rows = verify(root, manifest, key)
        total += 1
        if set(rows) != set(data[key]):
            raise ValueError('provenance mismatch: ' + key)
        domains = [r for r in rows if r[0] in (EXACT, SUFFIX)]
        if key in queue:
            local = Index()
            local.add(0,key,domains)
            overlaps = []
            for row in domains:
                status, full, part = prior.classify(row)
                if status != 'absent':
                    overlaps.append([row,status,full,part])
            entry = manifest['services'][key]
            reviewed[key] = dict(source=entry['source'], domains=len(domains),
                                 excludedNetworks=len(rows)-len(domains),
                                 earlierOverlaps=overlaps,
                                 before=entry['profile']['before'],
                                 sourceReview=inspect_source(entry['source'],local,lock))
        prior.add(rank,key,domains)
    if set(queue)-reviewed.keys() or set(order)!=set(data):
        raise ValueError('incomplete service inventory')
    for key, entry in manifest['services'].items():
        if 'members' in entry or entry.get('bulk',{}).get('scope')=='regional-fallback':
            verify(root, manifest, key)
            total += 1
    return dict(version=manifest['version'],clients=CLIENTS,verifiedSets=total,
                verifiedFiles=total*len(CLIENTS),business='unverified',device='unverified',
                services={key:reviewed[key] for key in queue})


if __name__ == '__main__':
    print(json.dumps(run(), ensure_ascii=False, indent=2))
