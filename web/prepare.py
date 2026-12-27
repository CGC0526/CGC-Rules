"""Build site from an independently verified release tree and optional CGC-Icons index."""
import re,json,hashlib,sys,shutil
from pathlib import Path as P
src,sha,target=P(sys.argv[1]),sys.argv[2],P(sys.argv[3])
if not re.fullmatch('[0-9a-f]{40}',sha):raise ValueError(sha)
m=json.loads((src/'manifest.json').read_bytes())
digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
if m['files']['provenance.json']['sha256']!=digest(src/'provenance.json'):raise ValueError('provenance')
ai_paths=[p for p in m['files'] if p.startswith('ai/')]
if ai_paths:
    if 'ai/catalog.json' not in ai_paths or 'ai/domains.json' not in ai_paths:raise ValueError('AI inventory')
    # Verify the entire mirror before making any of its paths available.
    for path in ai_paths:
        if not re.fullmatch(r'ai/(catalog|domains|details/[a-z0-9]+)\.json',path):raise ValueError(path)
        if digest(src/path)!=m['files'][path]['sha256']:raise ValueError('AI digest '+path)
bulk_paths=[v['bulk']['matchesPath'] for v in m['services'].values() if 'bulk' in v]
# The approved exact policy overlay has one owner and may not be rebound.
key,p='cn-business-direct','overrides/e18-direct-exact.list'
owners=[k for k,v in m['services'].items() if k==key or v.get('bulk',{}).get('matchesPath')==p or v.get('bulk',{}).get('scope')=='policy-exact-overlay']
if owners:
    if owners!=[key]:raise ValueError('invalid overlay owner')
    item=m['services'][key]
    bulk=item.get('bulk',{})
    if (bulk.get('matchesPath'),bulk.get('scope'),bulk.get('policy'),bulk.get('type'))!=(p,'policy-exact-overlay','DIRECT','DOMAIN') or p not in m['files'] or bulk.get('sha256')!=m['files'][p]['sha256']:
        raise ValueError('invalid overlay metadata')
    raw=(src/p).read_text().splitlines()
    if len(raw)!=item.get('count') or not raw or len(set(raw))!=len(raw) or not all(re.fullmatch(r'DOMAIN,[a-z0-9-]+(?:\.[a-z0-9-]+)+',x) for x in raw):
        raise ValueError('invalid exact overlay rows')
for path in bulk_paths:
    if (path not in ('sources/bulk/hagezi-light.txt','sources/native/sukka-reject-ip.txt','overrides/e18-direct-exact.list') and not re.fullmatch(r'sources/compat/data/compat-[a-z0-9-]+\.txt',path) and not re.fullmatch(r'sources/region-fallback/(mainland|overseas)-(fallback|regional)\.list',path)) or digest(src/path)!=m['files'][path]['sha256']:raise ValueError('bulk digest '+path)
from icon_map import resolve
active=json.loads(P(sys.argv[4]).read_text()) if len(sys.argv)>4 else None
source=json.loads(P(sys.argv[5]).read_text()) if len(sys.argv)>5 else None
discovery=json.loads((src/'ai/catalog.json').read_text()) if ai_paths else {}
icons,icon_meta=resolve(m,discovery,active,source)
# Only after all source validation succeeds may the output directory be updated.
target.mkdir(parents=True,exist_ok=True)
shutil.copy(P(__file__).with_name('index.html'),target/'index.html')
shutil.copy(src/'manifest.json',target/'fallback.json')
shutil.copy(src/'provenance.json',target/'provenance.json')
if (target/'ai').exists():shutil.rmtree(target/'ai')
for path in ai_paths+bulk_paths:
    dest=target/path;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy(src/path,dest)
(target/'icons.json').write_text(json.dumps(icons,ensure_ascii=False))
(target/'icon-meta.json').write_text(json.dumps(icon_meta,ensure_ascii=False))
# Release metadata is written last so partially copied output is never advertised as a new verified snapshot.
(target/'release.json').write_text(json.dumps(dict(ref=sha,hash=digest(src/'manifest.json'),aiMirror=bool(ai_paths))))
print('icon links',len(icons))
