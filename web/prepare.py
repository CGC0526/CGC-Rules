"""Build site from an independently verified release tree and optional CGC-Icons index."""
import re,json,hashlib,sys,shutil
from pathlib import Path as P
src,sha,target=P(sys.argv[1]),sys.argv[2],P(sys.argv[3])
if not re.fullmatch('[0-9a-f]{40}',sha):raise ValueError(sha)
target.mkdir(parents=True,exist_ok=True)
m=json.loads((src/'manifest.json').read_bytes())
digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
if m['files']['provenance.json']['sha256']!=digest(src/'provenance.json'):raise ValueError('provenance')
shutil.copy(P(__file__).with_name('index.html'),target/'index.html')
shutil.copy(src/'manifest.json',target/'fallback.json')
shutil.copy(src/'provenance.json',target/'provenance.json')
(target/'release.json').write_text(json.dumps(dict(ref=sha,hash=digest(src/'manifest.json'))))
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
(target/'icons.json').write_text(json.dumps(icons,ensure_ascii=False))
print('icon links',len(icons))
