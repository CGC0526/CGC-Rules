"""Compare domain coverage in compiled subscriptions. No network or policy inference."""
import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

EXACT, SUFFIX = 'DOMAIN', 'DOMAIN-SUFFIX'


def ancestors(name):
    while '.' in name:
        name = name.split('.', 1)[1]
        yield name


class Index:
    """Retain earliest owner and one deterministic witness for each intersection."""
    def __init__(self):
        self.rows = {}
        self.children = {}

    def add(self, rank, owner, rows):
        for kind, name in sorted(rows):
            witness = (rank, owner, kind, name)
            self.rows.setdefault((kind, name), witness)
            for parent in ancestors(name):
                self.children.setdefault(parent, witness)

    def classify(self, row):
        kind, name = row
        candidates = [self.rows.get(row), self.rows.get((SUFFIX, name))]
        candidates.extend(self.rows.get((SUFFIX, p)) for p in ancestors(name))
        full = min(filter(None, candidates), default=None)
        partial = None
        if kind == SUFFIX:
            partial = min(filter(None, [self.rows.get((EXACT, name)),
                                        self.children.get(name)]), default=None)
        if full:
            return 'covered', full, partial if partial and partial[0] < full[0] else None
        return ('partial', None, partial) if partial else ('absent', None, None)


def compare(target, selection):
    index = Index()
    for rank, (owner, rows) in enumerate(selection):
        index.add(rank, owner, rows)
    return [(row, *index.classify(row)) for row in sorted(target)]


CLIENTS = ('Surge', 'Loon', 'Shadowrocket', 'Stash', 'mihomo')


def decode_combined(raw, yaml):
    lines = raw.decode('utf-8-sig').splitlines()
    if yaml:
        if not lines or lines.pop(0) != 'payload:':
            raise ValueError('invalid payload')
        for i, line in enumerate(lines):
            if not line.startswith('  - "') or not line.endswith('"'):
                raise ValueError('unsupported YAML payload row')
            lines[i] = json.loads(line[4:])
    for line in lines:
        if not line or line.startswith(('#', ';', '//')):
            continue
        kind, _, value = line.partition(',')
        if kind in (EXACT, SUFFIX) and (not value or ',' in value):
            raise ValueError('unsupported domain syntax: ' + line)
        yield kind, value


def report(root, target, ids, detail=False, client='Loon'):
    if client not in CLIENTS:
        raise ValueError('unknown client')
    yaml = client in ('Stash', 'mihomo')
    prefix = client + ('/classical/' if yaml else '/combined/')
    manifest = json.loads((root / 'manifest.json').read_bytes())
    paths = {Path(p).stem: (p, d) for p, d in manifest["files"].items()
             if p.startswith(prefix) and p.endswith('.yaml' if yaml else '.list')}
    if len(ids) != len(set(ids)):
        raise ValueError('duplicate subscription')
    sources = []
    excluded = Counter()

    def load(key, role):
        if key not in paths:
            raise ValueError('unknown combined subscription: ' + key)
        path, meta = paths[key]
        raw = (root / path).read_bytes()
        sha = hashlib.sha256(raw).hexdigest()
        if sha != meta['sha256']:
            raise ValueError('manifest mismatch: ' + path)
        sources.append([role, key, sha])
        rows = set()
        for kind, name in decode_combined(raw, yaml):
            if kind in (EXACT, SUFFIX) and ',' not in name:
                rows.add((kind, name.lower()))
            else:
                excluded[role + ':' + kind] += 1
        return rows

    reference = load(target, 'target')
    if not reference:
        raise ValueError('no comparable target domains')
    results = compare(reference, [(key, load(key, 'selected')) for key in ids])
    counts = Counter(item[1] for item in results)
    result = dict(schema=1, scope=prefix.rstrip('/')+':domain-only', inputs=sources,
                  inputHash=hashlib.sha256(json.dumps(sources).encode()).hexdigest(),
                  excluded=dict(excluded), targetRows=len(reference),
                  earlierPartial=sum(bool(full and part) for _, _, full, part in results),
                  **{k: counts[k] for k in ('covered', 'partial', 'absent')})
    if detail:
        result['rows'] = results
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--client', choices=CLIENTS, default='Loon')
    parser.add_argument('target')
    parser.add_argument('selected', nargs='+')
    parser.add_argument('--detail', action='store_true')
    parser.add_argument('--require-domain-cover', action='store_true')
    args = parser.parse_args()
    try:
        output = report(Path('dist'), args.target, args.selected, args.detail, args.client)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(output, ensure_ascii=False, indent=2))
    if args.require_domain_cover and (output['partial'] or output['absent']):
        raise SystemExit(1)
