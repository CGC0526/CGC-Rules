"""Single daily read-only check. Stage only hash-locked changes, never live promotion."""
import sys,json,gzip,base64,hashlib,subprocess,datetime,re
from pathlib import Path as P
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,str(P.cwd()))
from build.compat import load,parse,semantic,digest,types,require
from build.verify import get
def probe(item,fetch=get):
    k,r=item
    try:
        b=fetch(r['liveUrl']);lines,rs=parse(b,r['ruleType'])
        h=digest(b)
        return k,dict(state='unchanged' if h==r['sha256'] else 'byte-only' if semantic(rs)==r['semanticSha256'] else 'selector-changed',count=len(lines),semantic=semantic(rs),sha256=h,types={'DOMAIN-SET':len(lines)} if r['ruleType']=='DOMAIN-SET' else types(rs)),b
    except Exception as e:return k,dict(state='unavailable-or-invalid',reason=str(e)[:200]),None
def watch(strict=False,stage=False,fetch=get):
    reg,projects,snap=load()
    with ThreadPoolExecutor(8) as ex:results=list(ex.map(lambda it:probe(it,fetch),reg.items()))
    changes={k:d for k,d,b in results if d['state']!='unchanged'}
    license_changes={}
    source_graph_changes={}
    for k,p in projects.items():
        if not p.get('documentationLiveUrl'):continue
        try:
            if digest(fetch(p['documentationLiveUrl']))!=p['documentationSha256']:source_graph_changes[k]='source documentation changed'
        except Exception:source_graph_changes[k]='source documentation unavailable'
    for k,d in source_graph_changes.items():print('::warning::',k,d,'review ancestry before update')
    for k,p in projects.items():
        if not p.get('licenseLiveUrl'):continue
        try:
            if digest(fetch(p['licenseLiveUrl']))!=p['licenseSha256']:license_changes[k]='changed'
        except Exception:license_changes[k]='unavailable'
    print('Compatibility source inventory',len(results),'unchanged',len(results)-len(changes),'changed or unavailable',len(changes),'license changes',len(license_changes))
    for k,d in changes.items():print('::warning::',k,d['state'],d.get('count'),d.get('reason',''))
    for k,d in license_changes.items():print('::warning::',k,'license',d)
    if stage and changes:
        require(not license_changes and not source_graph_changes and all(d['state']!='unavailable-or-invalid' for d in changes.values()),'source or license unavailable; manual review')
        # Do not change a previously equivalent primary service automatically.
        require(not any(reg[k]['reusePath'] and d['state']=='selector-changed' for k,d in changes.items()),'reused primary selector changed; separate review required')
        target=P('.audit')/('compat-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ'));target.mkdir(parents=True,exist_ok=False)
        diff={};ref_cache={}
        for k,d,b in results:
            if d['state']=='unchanged':continue
            r=reg[k];ls,rs=parse(b,r['ruleType'])
            if k in snap:
                a=set(parse(snap[k],r['ruleType'])[0]);n=set(ls);diff[k]=dict(added=sorted(n-a),removed=sorted(a-n),types=d['types'])
                snap[k]=b
            # Resolve producer ref and verify raw source, not a guessed version.
            refkey=(r['project'],r['ref'])
            if refkey not in ref_cache:
                result=subprocess.check_output(['git','ls-remote',projects[r['project']]['repository']+'.git','refs/heads/'+r['ref']],text=True,timeout=30).split()
                ref_cache[refkey]=result[0] if result else None
            rev=ref_cache[refkey];pin=f"https://raw.githubusercontent.com/{r['project']}/{rev}/{r['path']}" if rev else r['liveUrl']
            try:exact=bool(rev) and fetch(pin)==b
            except Exception:exact=False
            if not exact and r['project']!='SukkaLab/ruleset.skk.moe':raise ValueError('producer/CDN mismatch '+k)
            headers=[x for x in b.decode('utf-8-sig').splitlines() if x.lstrip().startswith(('#','//',';'))]
            refs=sorted(set(re.findall(r'https://[^\s<>"\)]+','\n'.join(headers))))
            r['references']=[u for u in refs if len(u)<500 and not re.search(r'(?i)[?&](token|password|api_key|access_token)=',u)]
            r.update(sourceUrl=pin if exact else r['liveUrl'],pinnedExact=exact,sourceRevision=rev if exact else None,count=len(ls),sha256=d['sha256'],selectorSha256=digest(('\n'.join(ls)+'\n').encode()),semanticSha256=d['semantic'],types=d['types'])
        (target/'lock.json').write_text(json.dumps(reg,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
        (target/'snapshot.json.gz').write_bytes(gzip.compress(json.dumps({k:base64.b64encode(b).decode() for k,b in snap.items()},sort_keys=True,separators=(',',':')).encode(),mtime=0,compresslevel=9))
        (target/'changes.json').write_text(json.dumps(diff,ensure_ascii=False,indent=2)+'\n')
        print('isolated stage only',target)
    return int(strict and bool(changes or license_changes))
if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--strict',action='store_true');p.add_argument('--stage',action='store_true');a=p.parse_args();raise SystemExit(watch(a.strict,a.stage))
