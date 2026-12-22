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
    runtime=json.loads(Path('.audit/mihomo-ready.json').read_bytes())
    times=sorted(row['readySeconds'] for row in runtime['batches'])
    count=sum(row['providers'] for row in runtime['batches'])
    if not times or runtime['providers']!=count or count!=sum(p.startswith('mihomo/') for p in json.loads(Path('dist/manifest.json').read_bytes())['files']):
        raise ValueError('incomplete provider timing evidence')
    runtime.update(p50=times[(len(times)-1)//2],p95=times[(95*len(times)-1)//100])
    Path('.audit/metrics.json').write_text(json.dumps(dict(
        prior=old,current=new,device=None,linuxMihomo=runtime,
        mrsTrial=json.loads(Path('.audit/mrs.json').read_bytes()),
        linux_harness_including_download=Path(sys.argv[2]).read_text().splitlines()
    ),indent=2))
