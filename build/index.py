"""Generate a release-specific, portable catalog from an accepted manifest."""
import json,csv,sys,re
from pathlib import Path as P
sha=sys.argv[1]
if not re.fullmatch('[a-f0-9]{40}',sha):raise ValueError('supply full release SHA')
m=json.loads(P('dist/manifest.json').read_text())
base='https://raw.githubusercontent.com/CGC0526/CGC-Rules/'
with open('docs/catalog.csv','w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f,lineterminator='\n')
 w.writerow('id aliases client format count bytes SHA256 Stable Fixed'.split())
 for p,d in m['files'].items():
    if 'client' not in d:continue
    k=d['id']
    w.writerow([k,' / '.join(m['services'][k]['aliases']),d['client'],d['format'],d['count'],d['bytes'],d['sha256'],base+'stable/'+p,base+sha+'/'+p])
table=['# 服务目录 · '+m['version'],'','每行按单份组合版计数。所有格式和固定地址见 [CSV](catalog.csv)。同一域名可出现在多种格式及组合，不能累加。','','| ID | 名称与别名 | 条数 | 来源或成员 |','|---|---|---:|---|']
for k,d in m['services'].items():
 table.append('| '+' | '.join([k,' / '.join(d['aliases']),str(d['count']),d.get('source') or ', '.join(d['members'])])+' |')
P('docs/CATALOG.md').write_text('\n'.join(table)+'\n')
