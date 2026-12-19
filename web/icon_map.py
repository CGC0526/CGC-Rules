"""Resolve reviewed service identities to active CGC-Icons artwork. No fuzzy lookup."""
import json,re
from collections import defaultdict
from pathlib import Path
URL=re.compile(r'https://raw\.githubusercontent\.com/CGC0526/CGC-Icons/[a-f0-9]{40}/[^?#]+\.png\Z')
PROFILE=Path(__file__).resolve().parent.parent/'profiles/site-icons.json'

def resolve(manifest,discovery,active=None,source=None,profile=None):
    profile=profile or json.loads(PROFILE.read_text())
    byname=defaultdict(set); byid={}
    for x in (active or {}).get('icons',[]):
        if URL.fullmatch(x['url']):byname[x['name']].add(x['url'])
    for x in (source or {}).get('icons',[]):
        if x.get('icon_id') and URL.fullmatch(x.get('url','')) and x['url'] in byname[x['name']]:
            if x['icon_id'] in byid and byid[x['icon_id']]!=x:raise ValueError('duplicate icon ID')
            byid[x['icon_id']]=x
    def lookup(item):
        if not item:return None
        if source is not None:
            x=byid.get(item['iconId'])
            return (x['url'],x['name']) if x else None
        urls=byname.get(item['name'],set())
        return (next(iter(urls)),item['name']) if len(urls)==1 else None
    links={}; meta={}
    for k,item in manifest['services'].items():
        group='members' in item
        category=k if group else discovery.get('ids',{}).get(k,{}).get('primaryCategory', '')
        label=discovery.get('categories',{}).get(category,category)
        entry=profile['services'].get(k) if not group else None
        got=lookup(entry)
        kind=entry['kind'] if got else 'category'
        if not got:
            entry=profile['categories'].get(category)
            got=lookup(entry)
        if got:
            url,name=got; links[k]=url
            meta[k]={'kind':kind,'iconId':entry['iconId'],'name':name,'category':label}
        else:
            meta[k]={'kind':'initial','category':label}
    return links,meta
