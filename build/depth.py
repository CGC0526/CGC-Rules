import json
from pathlib import Path
m=json.loads(Path('dist/manifest.json').read_bytes())
items=[x for x in json.loads(Path('dist/provenance.json').read_bytes()) if m['services'][x['owner']]['count']==1]
lines=['# 单规则覆盖表 · '+m['version'],'',f'共 {len(items)} 个单项仅包含一条匹配。DOMAIN 仅限精确主机，DOMAIN-SUFFIX 涵盖根域和子域。优先核查认证、下载、媒体、API 和专用 CDN。仅在确认归属后补充。','','| ID | 类型 | 当前范围 | 来源键 |','|---|---|---|---|']
for r in sorted(items,key=lambda x:(x['type'],x['owner'])):
    lines.append('| '+' | '.join(r[k] for k in ['owner','type','value','source'])+' |')
Path('docs/DEPTH.md').write_text('\n'.join(lines)+'\n')
