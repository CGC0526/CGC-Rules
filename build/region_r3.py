"""Narrow R3 evidence admission. Pinned upstream and generic PSL gates are untouched."""
import datetime,json
from pathlib import Path
from urllib.parse import urlsplit
REGISTRY=Path('overrides/region-r3-reviewed.json')
ALLOWED={
 'government-cn':{'gov.cn'},
 'samsclub-cn':{'samsclub.cn'}, 'yonghui':{'yonghui.com.cn'}, 'teld':{'teld.cn'},
 'tencent-meeting-cn':{'meeting.tencent.com','wemeet.tencent.com','tencentmeeting.cn'},
}
GOV_PROOFS={'https://www.cac.gov.cn/2018-09/06/c_1123388987.htm','https://www.cac.gov.cn/2024-05/22/c_1718054910848581.htm'}
def read_registry():
    from build.compile import need
    raw=REGISTRY.read_text()
    reg=json.loads(raw)
    need(set(reg)=={'schema','entries'} and reg['schema']==1 and isinstance(reg['entries'],list),'R3 schema')
    return raw,reg['entries']
def validate(core,sets,entries):
    from build.compile import host,need
    from build.region_fallback import SHARED,tails,intersects
    evidence=json.loads(Path('overrides/evidence.json').read_text())
    allowed={(k,h) for k,hs in ALLOWED.items() for h in hs}
    seen=set(); added=[]
    for e in entries:
        need(set(e)=={'owner','type','host','region','proof','status','reviewed','kind'},'R3 entry fields')
        k,h=e['owner'],e['host']; row=('DOMAIN-SUFFIX',h)
        need((k,h) in allowed-seen and host(h)==h and '.' in h and e['type']==row[0] and e['region']=='mainland-regional' and e['status']=='reviewed-dev',('R3 admission',k,h))
        need(row in core[k] and set(tails(h)).isdisjoint(SHARED),('R3 ownership/shared',h))
        need(e['proof']==evidence['@'+k] and len(e['proof'])>0 and len(set(e['proof']))==len(e['proof']),('R3 evidence',h))
        for u in e['proof']:
            z=urlsplit(u);need(z.scheme=='https' and z.hostname and not z.username and not z.password,('R3 HTTPS',h))
        need(datetime.date.fromisoformat(e['reviewed']).isoformat()==e['reviewed'],'R3 review date')
        if h=='gov.cn':
            need(k=='government-cn' and e['kind']=='government-reserved-namespace' and GOV_PROOFS<=set(e['proof']),'reserved namespace requires explicit specific official proof')
        else:
            need(e['kind']=='dedicated-domestic-service','R3 dedicated service only')
        need(not any(intersects([row],v[2]) or intersects(v[2],[row]) for v in sets.values()),('R3 prior regional intersection',h))
        need(not intersects([row],added) and not intersects(added,[row]),('R3 within-registry overlap',h))
        seen.add((k,h));added.append(row)
    need(seen==allowed,'R3 reviewed roster incomplete')
    return sorted(added)
