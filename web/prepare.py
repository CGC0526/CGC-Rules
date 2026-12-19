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
icons={}
if len(sys.argv)>4:
 def key(s):return re.sub(r'[ _-]','',s.lower())
 lib={}
 for item in json.loads(P(sys.argv[4]).read_text())['icons']:
    if '·' not in item['name'] and re.fullmatch(r'https://raw\.githubusercontent\.com/CGC0526/CGC-Icons/[a-f0-9]{40}/[^?#]+\.png',item['url']):
        lib.setdefault(key(item['name']),item['url'])
 synonyms={'openai':'ChatGPT','anthropic':'Claude','apple-intelligence':'Siri AI','apple-tvplus':'Apple TV','apple-maps':'Apple 地图','apple-account':'Apple Account','xai':'Grok','google-play':'Google Play','translate':'Google Translate','github-copilot':'GitHub Copilot','google-scholar':'Google Scholar','disney':'Disney+','xbox':'Xbox','ms-teams':'Microsoft Teams','steam':'Steam','ai-tools':'AI'}
 for k,d in m['services'].items():
    for n in [synonyms.get(k,''),k,*d['aliases']]:
        if n and key(n) in lib:
            icons[k]=lib[key(n)]
            break
# Only after all source validation succeeds may the output directory be updated.
target.mkdir(parents=True,exist_ok=True)
shutil.copy(P(__file__).with_name('index.html'),target/'index.html')
shutil.copy(src/'manifest.json',target/'fallback.json')
shutil.copy(src/'provenance.json',target/'provenance.json')
if (target/'ai').exists():shutil.rmtree(target/'ai')
for path in ai_paths:
    dest=target/path;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy(src/path,dest)
(target/'icons.json').write_text(json.dumps(icons,ensure_ascii=False))
# Release metadata is written last so partially copied output is never advertised as a new verified snapshot.
(target/'release.json').write_text(json.dumps(dict(ref=sha,hash=digest(src/'manifest.json'),aiMirror=bool(ai_paths))))
print('icon links',len(icons))
