"""Single daily read-only check. Stage only hash-locked changes, never live promotion."""
import sys,json,gzip,base64,hashlib,subprocess,datetime,re
from pathlib import Path as P
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,str(P.cwd()))
from build.compat import load,parse,semantic,digest,types,require
from build.verify import get
from build.source_signals import signal,authority,temporary,ok
from build.review_diff import evidence
def primary_url(r, revision=None):
    # If the reviewed artifact was reproduced byte-for-byte from the source repository,
    # check its current official GitHub path, not the CDN copy. Producer-only formats
    # with no proven exact upstream path retain their declared distribution endpoint.
    if not r.get('pinnedExact'):return r['liveUrl']
    name,ref,path=r['project'],revision or r['ref'],r['path']
    if name=='hagezi/dns-blocklists' and path=='dns-blocklists/wildcard/light-onlydomains.txt' and r['reusePath']=='Surge/domain/ads-hagezi-light.list':
        require(ref=='main' or re.fullmatch('[0-9a-f]{40}',ref),'invalid mirror revision')
        return 'https://gitlab.com/hagezi/mirror/-/raw/'+ref+'/'+path
    require(re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+',name)
        and re.fullmatch(r'[A-Za-z0-9_.-]+',ref)
        and re.fullmatch(r'[A-Za-z0-9_./@!+-]+',path)
        and all(p and p not in ('.','..') for p in path.split('/')),'bad official source path')
    return f'https://raw.githubusercontent.com/{name}/{ref}/{path}'
def probe(item,fetch=get):
    k,r=item
    try:
        b=fetch(primary_url(r));lines,rs=parse(b,r['ruleType'])
        h=digest(b)
        return k,dict(state='unchanged' if h==r['sha256'] else 'byte-only' if semantic(rs)==r['semanticSha256'] else 'selector-changed',count=len(lines),semantic=semantic(rs),sha256=h,types={'DOMAIN-SET':len(lines)} if r['ruleType']=='DOMAIN-SET' else types(rs)),b
    except Exception as e:return k,dict(state='unavailable-or-invalid',reason=str(e)[:200]),None
def source_doc_body(raw):
    # Ignore whitespace and known purely decorative badge lines, not links or notices.
    lines=raw.decode('utf-8-sig').splitlines()
    out=[]
    badge=re.compile(r'!?\[[^\]\n]*\]\(https://(?:img\.shields\.io|badgen\.net)/[^\s)]+\)')
    for line in lines:
        clean=' '.join(line.split())
        if not clean:continue
        if not badge.sub('',clean).strip():continue
        out.append(clean)
    return tuple(out)

def hagezi_statistics(body):
    """Ignore only numeric cells of known generated report rows; preserve text/links."""
    rows=[]
    link=r'\[Link\]\(https://(?:(?:cdn\.jsdelivr\.net/gh/|github\.com/)hagezi/(?:dns-blocklists|nrd)|gitlab\.com/hagezi/mirror/-/raw/main/dns-blocklists/)[^ )]*\)'
    def download_cell(field):
        return bool(re.fullmatch(link+'|(?::one: '+link+'<br>:two: '+link+'(?:<br>:three: '+link+')?)',field))
    for line in body:
        cells=[x.strip() for x in line.split('|')]
        if line.startswith('|') and line.endswith('|'):
            fields=cells[1:-1]
            if (len(fields)==5 and re.fullmatch(r':[a-z_]+:\[(Light|Normal|Pro|Pro\+\+|Ultimate|TIF)\]\(#[a-z]+\)',fields[0])
                    and re.fullmatch(r'\d+',fields[3])
                    and re.fullmatch(r'-|(?:Light|Mini|Medium): \d+(?:<br>Mini: \d+)?',fields[4])):
                fields[3]='<count>'
                fields[4]=re.sub(r'\d+','<count>',fields[4])
                line='|'.join(fields)
            elif (len(fields)>=2 and
                  (re.fullmatch(r'\d+',fields[0]) and all(download_cell(f) for f in fields[1:])
                   or len(fields)>=3 and re.fullmatch(r'Past \d+ days|\d+ days ago to (?:yesterday|\d+ days ago)',fields[0])
                   and re.fullmatch(r'\d+',fields[1]) and all(download_cell(f) for f in fields[2:]))):
                fields[0 if fields[0].isdigit() else 1]='<count>'
                line='|'.join(fields)
        if re.fullmatch(r'> - Stamus Labs: :green_circle: - [A-Z][a-z]{2}, \d{1,2} [A-Z][a-z]{2} \d{4} \d{2}:\d{2}:\d{2} UTC / \d+ domains',line):
            line='> - Stamus Labs: :green_circle: - <generated statistics>'
        rows.append(line)
    return tuple(rows)

def source_documentation(p,fetch=get):
    if not p.get('documentationLiveUrl'):return 'untracked'
    try:
        current=fetch(p['documentationLiveUrl'])
        if digest(current)==p['documentationSha256']:return 'unchanged'
        previous=fetch(p['documentation'])
        if digest(previous)!=p['documentationSha256']:return 'pinned documentation hash mismatch'
        a,b=source_doc_body(current),source_doc_body(previous)
        if p.get('repository') in ('https://github.com/hagezi/dns-blocklists','https://gitlab.com/hagezi/mirror'):
            a,b=hagezi_statistics(a),hagezi_statistics(b)
        return 'cosmetic only' if a==b else 'provenance or licensing text changed'
    except Exception as e:return 'documentation temporarily unavailable' if temporary(e) else 'documentation unavailable or invalid'
def change_risk(row,result,previous,current):
    """Count replacements, not just net change. Preserve order/type concerns."""
    if result['state']=='byte-only':return 'byte-change',{}
    if row['reusePath']:return 'scope-change',{}
    old,new=set(previous),set(current)
    added,removed=len(new-old),len(old-new)
    if added>len(old)*.2 or removed>len(old)*.1:code='large-change'
    elif old==new or set(row['types'])!=set(result['types']):code='scope-change'
    else:code='change'
    return code,dict(added=added,removed=removed)

def watch(strict=False,stage=False,fetch=get):
    reg,projects,snap=load()
    with ThreadPoolExecutor(8) as ex:results=list(ex.map(lambda it:probe(it,fetch),reg.items()))
    changes={k:d for k,d,b in results if d['state']!='unchanged'}
    license_changes={}
    source_graph_changes={}
    for k,p in projects.items():
        status=source_documentation(p,fetch)
        if status in ('unchanged','cosmetic only'):ok(k+'/documentation','authority','availability')
        if status=='cosmetic only':print(k,'documentation presentation updated; provenance text unchanged')
        elif status not in ('unchanged','untracked'):source_graph_changes[k]=status
    for k,d in source_graph_changes.items():
        signal('temporary' if d=='documentation temporarily unavailable' else 'critical',k+'/documentation',d,'availability' if d=='documentation temporarily unavailable' else 'authority')
        print('::warning::',k,d,'review ancestry before update')
    for k,p in projects.items():
        if not p.get('licenseLiveUrl'):continue
        if not authority(fetch,p['licenseLiveUrl'],p['licenseSha256'],k+'/license'):
            license_changes[k]='requires review'
    print('Compatibility source inventory',len(results),'unchanged',len(results)-len(changes),'changed or unavailable',len(changes),'license changes',len(license_changes))
    for k,d,b in results:
        if b is not None:ok(k,'availability')
        if k not in changes:
            ok(k,'data')
            continue
        row=reg[k]
        if b is None:
            signal('drift',k,d['state'],'availability')
        else:
            previous,current=(parse(snap[k],row['ruleType'])[0],parse(b,row['ruleType'])[0]) if k in snap else ([],[])
            code,delta=change_risk(row,d,previous,current)
            signal('drift',k,d['state'],code,before=row['sha256'],after=d['sha256'],newCount=d['count'],oldCount=row['count'],**delta)
            if k in snap:
                evidence('compat',k,row['sha256'],d['sha256'],previous,current,
                         semanticBefore=row['semanticSha256'],semanticAfter=d['semantic'])
        print('::warning::',k,d['state'],d.get('count'),d.get('reason',''))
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
            if rev and r['project']=='hagezi/dns-blocklists' and r['path']=='dns-blocklists/wildcard/light-onlydomains.txt':
                pin=primary_url(dict(r,pinnedExact=True),rev)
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
    return int(strict and bool(changes or license_changes or source_graph_changes))
if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--strict',action='store_true');p.add_argument('--stage',action='store_true');a=p.parse_args();raise SystemExit(watch(a.strict,a.stage))
