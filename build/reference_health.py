"""Read-only, sharded health check of explicit public first-party reference URLs.

A failed or redirected HTTP request is not proof of a service change, and never
authorizes a rule or lock edit. Do not fetch redirect targets or save page bodies.
"""
import argparse, datetime, hashlib, json
from collections import defaultdict, Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args): return None

def references(evidence):
    by_url=defaultdict(set)
    for source, urls in evidence.items():
        for url in urls:
            if url.startswith('https://'):
                by_url[url].add(source)
    return {u:sorted(v) for u,v in sorted(by_url.items())}

def shard(url):
    return int(hashlib.sha256(url.encode()).hexdigest()[:8],16)%7

def valid_url(url):
    try:
        p=urlsplit(url)
        port=p.port
    except ValueError:
        return False
    import ipaddress
    if p.hostname:
        try:
            ipaddress.ip_address(p.hostname);return False
        except ValueError:pass
    return (p.scheme=='https' and p.hostname and '.' in p.hostname and
            not p.username and not p.password and port in (None,443) and
            p.hostname not in ('localhost','127.0.0.1') and not p.hostname.endswith(('.local','.internal')))

def probe(url, opener=None, *, metadata=None):
    if not valid_url(url):return 'invalid-reference',None
    opener=opener or build_opener(NoRedirect)
    for method in ('HEAD','GET'):
        try:
            headers={'User-Agent':'CGC-Rules-source-health/1'}
            if method=='GET':headers['Range']='bytes=0-0'
            with opener.open(Request(url,headers=headers,method=method),timeout=12) as response:
                status=response.status
        except HTTPError as exc:
            status=exc.code
            if metadata is not None and 300 <= status < 400 and exc.headers:
                target = exc.headers.get('Location')
                if target:
                    metadata['targetHash'] = hashlib.sha256(target.encode()).hexdigest()
            exc.close()
        except (URLError,TimeoutError,OSError):
            return 'unreachable',None
        if status in (405,501) and method=='HEAD':
            continue
        if 200<=status<300:return 'reachable',status
        if 300<=status<400:return 'redirect-review',status
        if status in (404,410):return 'missing-review',status
        if status in (401,403,429):return 'blocked-or-limited',status
        if status>=500:return 'temporary-error',status
        return 'other-review',status
    return 'other-review',None

def watch_document(target, opener=None):
    """Check known domain anchors in a bounded official help document, not its instructions.
    A missing anchor, redirect or challenge only signals manual review.
    """
    url=target['url']
    if not valid_url(url):return 'invalid-reference',target['anchors']
    opener=opener or build_opener(NoRedirect)
    try:
        with opener.open(Request(url,headers={'User-Agent':'CGC-Rules-source-health/1'}),timeout=15) as response:
            if response.status!=200:return 'document-review',target['anchors']
            raw=response.read(4_000_001)
        if not raw or len(raw)>4_000_000:return 'document-review',target['anchors']
        import html
        body=html.unescape(raw.decode('utf-8','replace')).casefold()
        missing=[a for a in target['anchors'] if a.casefold() not in body]
        return ('anchors-missing-review' if missing else 'anchors-present'),missing
    except (HTTPError,URLError,TimeoutError,OSError):
        return 'document-review',target['anchors']

def run_watch(path='profiles/official-watch.json'):
    targets=json.loads(Path(path).read_text())
    with ThreadPoolExecutor(4) as pool:
        checks=list(pool.map(watch_document,targets.values()))
    for (id_, target),(status,missing) in zip(targets.items(),checks):
        print('official-domain evidence',id_,status,'missing/unread',missing)
    rows=[dict(item='official/'+k,status=status,missing=missing) for k,(status,missing) in zip(targets,checks)]
    import os
    if os.getenv('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'],'a',encoding='utf-8') as out:
            print('## Key official domain evidence (read only)',file=out)
            for k,(status,missing) in zip(targets,checks):
                print(f'- {k}: {status}; {len(missing)} anchors need review',file=out)
    return rows

def inspect_reference(url):
    metadata = {}
    return (*probe(url, metadata=metadata), metadata)


def run(all_refs=False, day=None, evidence_path='overrides/evidence.json'):
    refs=references(json.loads(Path(evidence_path).read_text()))
    day=day if day is not None else datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).weekday()
    urls=[u for u in refs if all_refs or shard(u)==day]
    with ThreadPoolExecutor(6) as pool:
        result=list(pool.map(inspect_reference,urls))
    rows=[dict(url=u,sources=refs[u],status=s,code=c,**extra) for u,(s,c,extra) in zip(urls,result)]
    review=[r for r in rows if r['status']!='reachable']
    totals=Counter(r['status'] for r in rows)
    print('public references',len(refs),'checked',len(rows),'shard','all' if all_refs else day,'results',dict(totals))
    for r in review:
        print(r['status'],r['code'],r['url'])
    import os
    summary=os.getenv('GITHUB_STEP_SUMMARY')
    if summary:
        with open(summary,'a',encoding='utf-8') as out:
            print('## First-party reference availability (read only)',f'- Checked: {len(rows)} / {len(refs)} URLs (weekly rotating shard)',f'- Results: {dict(totals)}', '- Redirects, blocked requests and missing documents require independent review; no rule changes are made.',sep='\n',file=out)
    return rows

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--all',action='store_true');ap.add_argument('--day',type=int,choices=range(7))
    ap.add_argument('--report',type=Path);args=ap.parse_args()
    refs=run(args.all,args.day)
    docs=run_watch()
    if args.report:
        args.report.parent.mkdir(parents=True,exist_ok=True)
        import subprocess
        source=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
        args.report.write_text(json.dumps(dict(source=source,references=refs,official=docs,complete=True),ensure_ascii=True,indent=2)+'\n')
