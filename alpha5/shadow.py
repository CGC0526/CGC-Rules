"""Recompile ordinary service and group subscriptions in memory against Fixed."""
import json,sys
from pathlib import Path
from collections import defaultdict, Counter
from .baseline import check,replay,digest,formats,reduce_group,PIN

HOST='meta.sr.ht'
TARGETS={'sourcehut','devtools','global-reviewed-expanded'}

def run(root,out):
    check(root.resolve() not in out.resolve().parents and root.resolve()!=out.resolve(),'output')
    m,paths,special,_,_=replay(root)
    rows=defaultdict(list)
    for x in json.loads((root/'provenance.json').read_bytes()):
        rows[x['owner']].append((x['type'],x['value']))
    check(rows['sourcehut']==[('DOMAIN-SUFFIX','sourcehut.org')],'base')
    rows['sourcehut'].append(('DOMAIN',HOST))
    changes={}
    seen=set()
    counts={}
    for k,v in m['services'].items():
        if k in special:continue
        rules=list(reduce_group([r for i in v['members'] for r in rows[i]])) if 'members' in v else rows[k]
        check(len(rules)==v['count']+int(k in TARGETS),k)
        if k in TARGETS:counts[k]=[v['count'],len(rules)]
        for c,fmt,part,body in formats(rules):
            yaml=c in ('Stash','mihomo')
            p=f"{c}/{fmt}/{k}."+('yaml' if yaml else 'list')
            check(p in paths[k] and p not in seen,p)
            seen.add(p)
            sha=digest(body.encode())
            old=m['files'][p]['sha256']
            if sha==old:continue
            check(k in TARGETS,p)
            line=HOST if fmt=='domain' else 'DOMAIN,'+HOST
            if yaml:line='  - "'+line+'"'
            lines=body.splitlines(keepends=True)
            check(lines.count(line+'\n')==1,p)
            lines.remove(line+'\n')
            check(digest(''.join(lines).encode())==old,p)
            changes[p]=dict(before=old,after=sha,added=line,recommended=v['recommended'][c]==fmt)
    check(seen=={p for k in paths if k not in special for p in paths[k]},'inventory')
    check(set(changes)=={p for k in TARGETS for p in paths[k]},'changed paths')
    check(sum(x['recommended'] for x in changes.values())==15,'recommended')
    canonical=len(changes)
    for p,q in m['shortPaths'].items():
        if p not in changes:continue
        check(q not in changes and m['files'][q]['sha256']==changes[p]['before'],q)
        changes[q]=dict(changes[p],aliasOf=p,recommended=False)
    check(canonical==27 and len(changes)==36,'alias inventory')
    data=dict(canonical=canonical,aliases=len(changes)-canonical,manifest=PIN,counts=counts,checked=len(seen),changes=changes)
    out.mkdir(parents=True)
    (out/'shadow.json').write_text(json.dumps(data,indent=2)+'\n')
    print(counts,len(seen),len(changes),Counter(p.split('/')[0] for p in changes))
if __name__=='__main__':run(*map(Path,sys.argv[1:]))
