"""Actual product sizes and Linux harness costs, never inferred phone performance."""
import json,sys
from pathlib import Path

def sizes(m):
    result={}
    for row in m['files'].values():
        if not row.get('client'):
            continue
        key=row['client']+'/'+row['format']
        item=result.setdefault(key,dict(files=0,bytes=0))
        item['files']+=1
        item['bytes']+=row['bytes']
    return result

if __name__=='__main__':
    old,new=[sizes(json.loads(Path(p).read_bytes())) for p in (sys.argv[1],'dist/manifest.json')]
    Path('.audit').mkdir(exist_ok=True)
    Path('.audit/metrics.json').write_text(json.dumps(dict(
        prior=old,current=new,device=None,
        linux_harness_including_download=Path(sys.argv[2]).read_text().splitlines()
    ),indent=2))
