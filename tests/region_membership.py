"""Verify explicit existing-service region category provenance, not geo-routing policy."""
import json
from pathlib import Path
def read(p):return json.loads(Path(p).read_text())
if __name__=='__main__':
    evidence=read('sources/region-classification.json')
    lock=read('sources/lock.json');groups=read('profiles/groups.json')
    manifest=read('dist/manifest.json');ids=read('dist/ai/catalog.json')['ids']
    assert evidence['commit']==lock['commit']
    source={l.split()[0]:l.split()[2] for l in Path('rules/services.tsv').read_text().splitlines()}
    all_groups=set()
    for group,members in evidence['groups'].items():
        assert set(members)==set(groups[group]) and not all_groups.intersection(members)
        assert ids[group]['requiresReview']
        assert 'upstream-region-classification' in ids[group]['reviewReasons']
        all_groups.update(members)
        expected_root='geolocation-cn' if group.startswith('mainland') else 'geolocation-!cn'
        for id_,path in members.items():
            assert path[0]==expected_root and path[-1]==source[id_] and len(path)==len(set(path))
            for a,b in zip(path,path[1:]):
                raw=Path('sources/data')/a
                assert str(raw) in lock['hashes']
                assert ['include:'+b] in [l.split('#')[0].split() for l in raw.read_text().splitlines()]
            assert manifest['services'][id_]['source']==path[-1]
    print(len(all_groups),'independent existing services with explicit upstream category chains')
