import subprocess,re,json,hashlib,sys
from pathlib import Path as P
from collections import Counter
def require(v,m):
    if not v:raise ValueError(m)
patterns=rb'(?i)(?:-----BEGIN (?:[A-Z]+ )?PRIVATE KEY|gh[pousr]_[a-z0-9]{32,}|github_pat_[a-z0-9_]{40,}|(?:ss|vmess|trojan|vless)://[^\s]{8,}|[?&](?:access_token|token|password|api_key)=[^\s]{5,}|https?://[^/\s]+:[^/\s]+@)'
for name in subprocess.check_output(['git','ls-files','-z']).decode().split('\0'):
    if not name:continue
    require(not name.endswith(('.conf','.key','.pem','.env','.p12')),name)
    require(not re.search(patterns,P(name).read_bytes()),name)
if sys.argv[1:] == ['--source-only']:
    print('Source sensitive-pattern tests passed')
    sys.exit(0)
m=json.loads(P('dist/manifest.json').read_text())
for alias,a in m['files'].items():
    if 'aliasOf' in a:
        p=a['aliasOf'];v=m['files'].get(p,{})
        require(alias!=p and v.get('client') and not a.get('client') and v['sha256']==a['sha256'] and v['bytes']==a['bytes'],alias)
        require((P('dist')/alias).read_bytes()==(P('dist')/p).read_bytes(),alias)
for p,alias in m.get('shortPaths',{}).items():
    require(m['files'][alias].get('aliasOf')==p,(p,alias))
for p in P('dist').rglob('*'):
    if p.is_file():require(not re.search(patterns,p.read_bytes()),p)
for k,obj in m['services'].items():
    entries=[d for d in m['files'].values() if d.get('id')==k]
    if obj.get('bulk',{}).get('scope')=='loon-native':
        require(len(entries)==1 and entries[0]['client']=='Loon' and entries[0]['format']=='combined' and entries[0]['count']==obj['count'],k)
        continue
    if obj.get('bulk',{}).get('scope')=='surge-native':
        require(any(x['client']=='Surge' and x['count']==obj['count'] for x in entries),k)
        require(all(x['count']==obj['count'] for x in entries),k)
        continue
    for client in ['Loon','Surge','Shadowrocket','Stash','mihomo']:
        part={x['format']:x['count'] for x in entries if x['client']==client}
        require(part.get('classical',part.get('combined'))==obj['count'],(client,k))
        if obj.get('bulk',{}).get('scope')=='native-ip-asn':
            require(not any(x in part for x in ('domain','non-ip','ipcidr')),(client,k))
            continue
        if client in ('Stash','mihomo','Surge'):
            require(part.get('domain',0)+part.get('ipcidr',part.get('ip',0))==obj['count'],(client,k))
        if client=='Surge':require(part.get('domain',0)==part.get('non-ip',0),k)
print('Inventory and sensitive-pattern tests passed')
