"""Read every public file and compare with a trusted local checkout."""
from pathlib import Path as P
from concurrent.futures import ThreadPoolExecutor
from urllib.request import build_opener,HTTPRedirectHandler,Request
from urllib.parse import urlsplit
from hashlib import sha256
import sys,time,json,re,http.client,threading,os
thread=threading.local()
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
        try:
            if os.getenv('GITHUB_ACTIONS') and url.startswith('https://raw.githubusercontent.com/'):
                if not getattr(thread,'conn',None):
                    thread.conn=http.client.HTTPSConnection('raw.githubusercontent.com',timeout=22)
                thread.conn.request('GET','/'+url.split('/',3)[3],headers={'User-Agent':'CGC-Rules-verifier/2'})
                f=thread.conn.getresponse()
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
            if getattr(thread,'conn',None):
                thread.conn.close()
                thread.conn=None
            if i==3:raise RuntimeError(f'{url}: {e}') from e
            time.sleep(2**i)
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
    with ThreadPoolExecutor(8) as pool:
        for i,_ in enumerate(pool.map(one,hashes),1):
            if i%100==0:print(ref,i,flush=True)
    print(ref,len(hashes),'passed',hashes['manifest.json'],flush=True)
if __name__=='__main__':verify(*sys.argv[1:])
