"""Read every public file and compare with a trusted local checkout."""
from pathlib import Path as P
from concurrent.futures import ThreadPoolExecutor
from urllib.request import build_opener,HTTPRedirectHandler,Request
from urllib.parse import urlsplit
from urllib.error import HTTPError
from hashlib import sha256
import sys,time,json,re,http.client,threading,os
import random
from email.utils import parsedate_to_datetime

thread=threading.local()
_lock=threading.Lock()
_resume=0.0
_interval=1/32

def throttle():
    global _resume, _interval
    while True:
        with _lock:
            now=time.monotonic()
            if now>=_resume:
                _resume=now+_interval
                _interval=max(1/32,_interval*0.995)
                return
            wait=_resume-now
        time.sleep(wait)

def cooldown(value,attempt):
    global _resume, _interval
    try:
        delay=int(value)
    except (ValueError,TypeError):
        try:
            delay=parsedate_to_datetime(value).timestamp()-time.time()
        except (ValueError,TypeError,OverflowError,AttributeError):
            delay=0
    with _lock:
        _interval=min(0.5,_interval*2)
        _resume=max(_resume,time.monotonic()+max(delay,2**(attempt+2))+random.random())

class Strict(HTTPRedirectHandler):
    def redirect_request(self,*args): return None
def upstream_headers(url):
    headers={'User-Agent':'CGC-Rules-verifier/1'}
    token=os.getenv('CGC_UPSTREAM_API_TOKEN')
    target=urlsplit(url)
    # Only opt in from Actions and never send the token to raw files or mirrors.
    # Strict also refuses redirects, so authorization cannot follow an upstream URL.
    if token and os.getenv('GITHUB_ACTIONS')=='true' and target.scheme=='https' and target.netloc=='api.github.com' and target.path.startswith('/repos/'):
        headers['Authorization']='Bearer '+token
        headers['Accept']='application/vnd.github+json'
    return headers
def get(url,limit=12000000,expected=None):
    for i in range(4):
        if expected: throttle()
        try:
            if os.getenv('GITHUB_ACTIONS') and url.startswith('https://raw.githubusercontent.com/'):
                if not getattr(thread,'conn',None):
                    thread.conn=http.client.HTTPSConnection('raw.githubusercontent.com',timeout=22)
                thread.conn.request('GET','/'+url.split('/',3)[3],headers={'User-Agent':'CGC-Rules-verifier/2'})
                f=thread.conn.getresponse()
                if f.status==429:cooldown(f.headers.get("Retry-After"),i)
                raw=f.read(limit+1)
                if not raw.strip() or len(raw)>limit or raw.lstrip().startswith(b'<') or f.status!=200:raise ValueError(f'HTTP {f.status} or invalid body')
                if expected and sha256(raw).hexdigest()!=expected:raise ValueError('digest differs')
                return raw
            with build_opener(Strict).open(Request(url,headers=upstream_headers(url)),timeout=18) as f:
                raw=f.read(limit+1)
                if not raw.strip() or len(raw)>limit or raw.lstrip().startswith(b'<') or f.status!=200:raise ValueError('invalid content')
                if expected and sha256(raw).hexdigest()!=expected:raise ValueError('digest differs')
                return raw
        except Exception as e:
            if isinstance(e,HTTPError) and e.code==429:cooldown(e.headers.get("Retry-After"),i)
            if getattr(thread,'conn',None):
                thread.conn.close()
                thread.conn=None
            if i==3:raise RuntimeError(f'{url}: {e}') from e
            time.sleep(2**i)
def absent(url):
    # A timeout, redirect, 403 or other unexpected response is not evidence of retirement.
    for i in range(3):
        throttle()
        try:
            with build_opener(Strict).open(Request(url,headers={'User-Agent':'CGC-Rules-verifier/1','Cache-Control':'no-cache'}),timeout=18) as f:
                f.read(1)
                if f.status==404:return
        except HTTPError as e:
            if e.code==404:return
            if e.code==429:cooldown(e.headers.get("Retry-After"),i)
            if i==2:raise
        except OSError:
            if i==2:raise
        if i<2:time.sleep(2**i)
    raise ValueError('retired path is still reachable: '+url)
def read_all(paths, one, workers=8):
    """Retry transient failures within this verification only. No trusted disk cache."""
    def attempt(path):
        try:
            one(path)
        except RuntimeError as err:
            cause=err.__cause__
            if isinstance(cause, HTTPError):
                transient=cause.code in (408,429,500,502,503,504)
            else:
                transient=isinstance(cause,(OSError,http.client.HTTPException)) or bool(
                    re.match(r'HTTP (408|429|500|502|503|504) ',str(cause)))
            if not transient:
                raise
            return path
    pending=list(paths)
    with ThreadPoolExecutor(workers) as pool:
        for round_no in range(3):
            failed=[]
            for i,path in enumerate(pool.map(attempt,pending),1):
                if path is not None:
                    failed.append(path)
                if i%500==0:
                    print('readback',i,'of',len(pending),'deferred',len(failed),flush=True)
                if len(failed)>=32:
                    raise RuntimeError('widespread readback failure; retain prior release')
            if not failed:
                return
            pending=failed
            if round_no<2:
                print('retry unresolved paths',len(pending),flush=True)
                time.sleep(5*(2**round_no))
    raise RuntimeError(('unverified public paths',pending))

def verify(ref,folder='dist',base='https://raw.githubusercontent.com/CGC0526/CGC-Rules'):
    if not re.fullmatch('[a-zA-Z0-9._-]+',ref):raise ValueError(ref)
    root=P(folder)
    m=(root/'manifest.json').read_bytes()
    hashes={k:d['sha256'] for k,d in json.loads(m)['files'].items()}
    hashes['manifest.json']=sha256(m).hexdigest()
    if set(hashes)!={str(p.relative_to(root)) for p in root.rglob('*') if p.is_file() and '.git' not in p.parts}:raise ValueError('unexpected paths')
    def one(p):
        if sha256((root/p).read_bytes()).hexdigest()!=hashes[p]:raise ValueError(p)
        get(f'{base}/{ref}/{p}',expected=hashes[p])
    print('verifying',ref,len(hashes),flush=True)
    read_all(hashes,one)
    # Check the public version again after retries and concurrent downloads.
    get(f'{base}/{ref}/manifest.json',expected=hashes['manifest.json'])
    reg=json.loads(m).get('retiredPaths',{})
    if reg:
        if __package__:
            from .retire import verify_targets
        else:
            from retire import verify_targets
        manifest=json.loads(m)
        verify_targets({'paths':reg},manifest['files'],manifest['shortPaths'])
        with ThreadPoolExecutor(12) as pool:list(pool.map(absent,(f'{base}/{ref}/{p}' for p in sorted(reg))))
        print(ref,len(reg),'retired paths confirmed HTTP 404',flush=True)
    print(ref,len(hashes),'passed',hashes['manifest.json'],flush=True)
if __name__=='__main__':verify(*sys.argv[1:])
