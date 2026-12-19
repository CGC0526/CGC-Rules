"""Short presentation paths, without changing permanent IDs or canonical payloads."""
import json,re,unicodedata
from collections import Counter
from pathlib import Path as P

BRAND={
 'abema':'ABEMA','ai':'AI','alipay':'支付宝','apple':'Apple','apple-tvplus':'Apple TV+',
 'atlassian':'Atlassian','bilibili':'哔哩哔哩','boc':'中国银行','cbs':'CBS','cdn':'CDN',
 'cmb':'招商银行','dazn':'DAZN','discord':'Discord','discoveryplus':'Discovery+',
 'disney':'Disney+','docker':'Docker','dropbox':'Dropbox','emby':'Emby','espn':'ESPN',
 'github':'GitHub','gitlab':'GitLab','hbo':'HBO','hulu':'Hulu','jetbrains':'JetBrains',
 'line':'LINE','linkedin':'LinkedIn','mastercard':'Mastercard','mega':'MEGA',
 'microsoft':'Microsoft','netflix':'Netflix','notion':'Notion','onedrive':'OneDrive',
 'openai':'ChatGPT','paypal':'PayPal','pikpak':'PikPak','playstation':'PlayStation',
 'primevideo':'Prime Video','protonmail':'Proton Mail','pypi':'PyPI','rust-crates':'Rust Crates',
 'speedtest':'Speedtest','steam':'Steam','stripe':'Stripe','suno':'Suno',
 'teamviewer':'TeamViewer','teams':'Microsoft Teams','telegram':'Telegram',
 'tiktok':'TikTok','twitter':'X / Twitter','udio':'Udio','visa':'Visa','wechat':'微信',
 'webex':'Webex','whatsapp':'WhatsApp','youtube':'YouTube',
}
WORDS={'ai':'AI','ip':'IP','cdn':'CDN','tv':'TV','dns':'DNS','cn':'CN','us':'US','uk':'UK','vpn':'VPN','pcdn':'PCDN','apns':'APNs'}
NAME_RE=re.compile(r'[a-z0-9]+(?:-[a-z0-9]+)*\Z')
def require(ok,msg):
    if not ok: raise ValueError(msg)
def alias_key(text):
    return unicodedata.normalize('NFKC',text).casefold().strip()
def readable(stem):
    return BRAND.get(stem) or ' '.join(WORDS.get(x,x[:1].upper()+x[1:]) for x in stem.split('-'))
def ordinary_title(k,v):
    if k in BRAND:return BRAND[k]
    if 'members' in v:
        title=v['aliases'][0]
        return re.sub(r'(端点精选|服务精选|厂商精选|精选)$',lambda m: {'端点精选':'端点','服务精选':'服务','厂商精选':'厂商','精选':''}[m.group()],title) or title
    plain=re.sub('[^a-z0-9]','',k)
    for a in v['aliases']:
        if a.isascii() and re.sub('[^a-z0-9]','',a.lower())==plain:return a
    return readable(k)
def native_base(reg):
    leaf=P(reg['path']).stem
    return re.sub('[^a-z0-9]+','-',leaf.lower()).strip('-')
def propose(k,r,reserved):
    base=native_base(r);t=set(r['types'])
    if t and all(x.startswith('IP-') for x in t):
        name=base+'-ip'
    elif r['ruleType']=='DOMAIN-SET':
        name=base+'-domains'
    elif base in reserved:
        name=base+('-domains' if t<= {'DOMAIN','DOMAIN-SUFFIX'} else '-rules')
    else:name=base
    return name
def special_title(stem):
    for suffix,qualifier in (('-domains','域名'),('-ip','IP'),('-rules','分流规则')):
        if stem.endswith(suffix):return readable(stem.removesuffix(suffix))+' · '+qualifier
    return readable(stem)
def build(info,files,index,out,write,retired=None):
    retired=retired or {}
    suppressed=set()
    cfg=json.loads(P('profiles/names.json').read_text())
    reg=json.loads(P('sources/compat/lock.json').read_text())
    for m in cfg.values():require(set(m)<=set(info),('naming config dangling IDs',set(m)-set(info)))
    stems={};titles={}
    for k,v in info.items():
        if k.startswith('compat-'):continue
        stems[k]=cfg['stems'].get(k,k)
        titles[k]=cfg['titles'].get(k,ordinary_title(k,v))
    reserved=set(stems.values())
    for k in sorted(set(info)&set(reg)):
        r=reg[k];stem=cfg['stems'].get(k) or propose(k,r,reserved)
        stems[k]=stem;titles[k]=cfg['titles'].get(k,special_title(stem))
    require(set(info)==set(stems)==set(titles),'incomplete naming')
    require(all(NAME_RE.fullmatch(s) and len(s)<=36 for s in stems.values()),'malformed short stem')
    require(len(set(stems.values()))==len(stems),('short stem collision',sorted(x for x in stems if list(stems.values()).count(stems[x])>1)))
    require(all(isinstance(a,str) and a.strip()==a and 0<len(a)<=42 for a in titles.values()),'bad display name')
    counts=Counter(alias_key(v) for v in titles.values())
    dup={k for k,v in titles.items() if counts[alias_key(v)]>1}
    require(not dup,('display title collision',sorted(dup)))
    canonical=[(p,d) for p,d in files.items() if 'client' in d]
    targets={}
    catalog=index['ai/catalog.json']
    for k,v in info.items():
        title,stem=titles[k],stems[k]
        v['displayName']=title; v['shortStem']=stem
        row=catalog['ids'][k];row['displayName']=title;row['shortStem']=stem
        detail=index[row['detail']]['ids'][k];detail['displayName']=title;detail['shortStem']=stem;detail['shortFormats']={}
        for key in {alias_key(title),alias_key(stem)}:
            catalog['aliases'][key]=sorted(set(catalog['aliases'].get(key,[]))|{k})
    for p,d in canonical:
        k=d['id'];c=d['client'];f=d['format']
        parent,leaf=p.rsplit('/',1);tail=leaf.rsplit('.',1)[-1]
        stem=stems[k]+('-ip' if f in ('ip','ipcidr') and not stems[k].endswith('-ip') else '')
        default=parent+'/'+stem+'.'+tail
        former=cfg['formerStems'].get(k,[])
        require(len(former)==len(set(former)),k)
        variants=[default,*[parent+'/'+legacy+('-ip' if f in ('ip','ipcidr') and not legacy.endswith('-ip') else '')+'.'+tail for legacy in former if NAME_RE.fullmatch(legacy)]]
        require(len(variants)==len(former)+1,k)
        # Keep the old spelling live for existing subscriptions. A separate
        # client/format namespace prevents overwriting a standalone service
        # whose shorter basename is already in use for different rules.
        preferred=default
        if stem.endswith('-domains'):
            require(f in {'combined','non-ip','domain','classical'},(p,'unsupported domain alias format'))
            preferred=f'{c}/short/{f}/{stem.removesuffix("-domains")}.{tail}'
            variants.append(preferred)
        for alias in set(variants)-{p}:
            if alias in retired:
                require(alias!=preferred and retired[alias]['canonical']==p and retired[alias]['replacement']==preferred,(p,alias,'retirement must match generated short alias'))
                suppressed.add(alias)
                continue
            require(alias not in files,(p,alias,'subscription alias collision'))
            raw=(out/p).read_bytes()
            write(alias,raw.decode('utf-8'),aliasOf=p)
            require(files[alias]['sha256']==d['sha256'] and files[alias]['bytes']==d['bytes'],alias)
        if preferred!=p:targets[p]=preferred
        row=catalog['ids'][k];detail=index[row['detail']]['ids'][k]
        detail['shortFormats'].setdefault(c,{})[f]=preferred
    require(suppressed==set(retired),'retirement registry contains a non-generated or canonical alias')
    catalog['refResolution']['shortFormats']='Prefer the matching client/format in shortFormats; fall back to formats. Both are byte-identical; specifically retired legacy aliases are listed in the manifest.'
    return targets
