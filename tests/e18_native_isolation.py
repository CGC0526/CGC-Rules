#!/usr/bin/env python3
"""Deferred real Mihomo single-provider gate. Requires official pinned gzip and a
runner permitting loopback TCP. Never installs, modifies VPN, or accesses test
hostnames externally. Fixture HTTP and both mock upstreams are loopback only.
E18: run separately against original E17 and the distinct revised overlay.
"""
import argparse, contextlib, gzip, hashlib, http.server, json, os, pathlib, queue, secrets, socket, subprocess, tempfile, threading, time, urllib.error, urllib.request
D=json.loads(pathlib.Path(__file__).with_name('e18-cases.json').read_text())
EXPECTED,CASES=D['EXPECTED'],D['CASES']
CANDIDATE='7f37b769189b4950716d42c4ef3dbd4681bb7ad3'
SOURCE='e100cdf4dcce95643a4deddf84dd9ef6d9d63f12'
def sha(b):return hashlib.sha256(b).hexdigest()

PIN='9380a643f794c115f4ac25ee6a78267e88992290222dea2b3e3523ae5e622ccb'
VERSION='v1.19.35'
opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
def port():
    with socket.socket() as s:
        s.bind(('127.0.0.1',0));return s.getsockname()[1]
def config(cport,mport,provider_port,hit,miss,behavior,secret):
    assert behavior in ('classical','domain')
    return {'port':0,'socks-port':0,'mixed-port':mport,'redir-port':0,'tproxy-port':0,'allow-lan':False,'bind-address':'127.0.0.1',
      'external-controller':f'127.0.0.1:{cport}','secret':secret,'mode':'rule','log-level':'info','ipv6':False,'geodata-auto-update':False,'tun':{'enable':False},'dns':{'enable':False},'profile':{'store-selected':False,'store-fake-ip':False},
      'proxies':[{'name':'MARK-HIT','type':'http','server':'127.0.0.1','port':hit},{'name':'MARK-MISS','type':'http','server':'127.0.0.1','port':miss}],
      'rule-providers':{'target':{'type':'http','behavior':behavior,'format':'yaml','url':f'http://127.0.0.1:{provider_port}/candidate.yaml','path':'./providers/target.yaml','proxy':'DIRECT','interval':86400}},
      'rules':['IP-CIDR,127.0.0.1/32,DIRECT,no-resolve','RULE-SET,target,MARK-HIT','MATCH,MARK-MISS']}
class Fixture(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        b=self.server.data;mode=self.server.mode
        self.server.requests.append(mode)
        if mode=='503':self.send_error(503,'offline fixture');return
        self.send_response(200);self.send_header('Content-Length',str(len(b)));self.end_headers()
        self.wfile.write(b[:len(b)//2] if mode=='truncated' else b)
        if mode=='truncated':self.close_connection=True
    def log_message(self,*args):pass
class MockUpstream(http.server.BaseHTTPRequestHandler):
    def do_CONNECT(self):
        # Complete only the local mock CONNECT; never dial the requested host.
        # Echo the tunnel nonce plus actual selected proxy and CONNECT authority.
        self.send_response(200,'Local mock tunnel');self.end_headers();self.wfile.flush()
        self.connection.settimeout(3)
        try:
            token=self.rfile.readline(200).decode('ascii').strip()
            if token.startswith('CGC-'):
                self.server.events.put((token,self.server.marker,self.path))
                self.wfile.write((self.server.marker+' '+self.path+' '+token+'\n').encode('ascii'))
                self.wfile.flush()
        except (OSError,UnicodeError):pass
    def do_GET(self):
        self.send_error(405,'CONNECT only')
    def log_message(self,*args):pass
@contextlib.contextmanager
def server(handler,**attrs):
    s=http.server.ThreadingHTTPServer(('127.0.0.1',0),handler)
    for k,v in attrs.items():setattr(s,k,v)
    t=threading.Thread(target=s.serve_forever,daemon=True);t.start()
    try:yield s
    finally:s.shutdown();s.server_close();t.join(timeout=3)
def api(cport,secret,method='GET',path='/providers/rules'):
    req=urllib.request.Request(f'http://127.0.0.1:{cport}{path}',method=method,headers={'Authorization':'Bearer '+secret})
    with opener.open(req,timeout=3) as res:
        b=res.read();return res.status,json.loads(b) if b else {}
def state(cport,secret):
    try:
        _,d=api(cport,secret);p=d.get('providers',{})
        if set(p)!={'target'}:return {'error':'provider inventory not exactly target','providers':list(p)}
        v=p['target'];return {k:v.get(k) for k in ('ruleCount','behavior','vehicleType','updatedAt')}
    except Exception as e:return {'error':type(e).__name__+': '+str(e)}
def await_count(process,cport,secret,expected,seconds=25,poll=.1):
    begin=time.monotonic();observed={}
    while time.monotonic()-begin<seconds:
        if process.poll() is not None:return False,observed,time.monotonic()-begin
        observed=state(cport,secret)
        if observed.get('ruleCount')==expected:return True,observed,time.monotonic()-begin
        time.sleep(poll)
    return False,observed,time.monotonic()-begin
def rss(pid):
    try:return {k.strip():v.strip() for line in pathlib.Path(f'/proc/{pid}/status').read_text().splitlines() if ':' in line for k,v in [line.split(':',1)] if k in ('VmRSS','VmHWM')}
    except OSError:return {}
@contextlib.contextmanager
def start(core,root,cfg,log):
    (root/'config.yaml').write_text(json.dumps(cfg))
    with log.open('ab') as fd:
        p=subprocess.Popen([str(core),'-d',str(root)],stdout=fd,stderr=subprocess.STDOUT)
        try:yield p
        finally:
            if p.poll() is None:
                p.terminate()
                try:p.wait(timeout=5)
                except subprocess.TimeoutExpired:p.kill();p.wait(timeout=5)
def route(mport,events,host,expected,deadline=None):
    def limit():
        if deadline is None:return 4
        remaining=deadline-time.monotonic()
        if remaining<=0:raise TimeoutError('readiness deadline')
        return min(4,remaining)
    meta={'start':time.monotonic(),'status':None}
    # The core may acknowledge CONNECT before selecting/dialing the upstream.
    # A per-request nonce returned through that actual tunnel is the proof;
    # the mock arrival must also agree with the nonce and authority.
    token='CGC-'+secrets.token_hex(16)
    t0=time.perf_counter()
    try:
        with socket.create_connection(('127.0.0.1',mport),timeout=limit()) as s:
            s.settimeout(limit());meta['sourcePort']=s.getsockname()[1]
            with s.makefile('rb') as f:
                s.sendall(f'CONNECT {host}:443 HTTP/1.1\r\nHost: {host}:443\r\n\r\n'.encode())
                status=f.readline(1024).decode('ascii',errors='replace').strip()
                meta['status']=status
                if ' 200 ' not in status:raise RuntimeError('CONNECT rejected: '+status)
                while True:
                    line=f.readline(4096)
                    if line in (b'\r\n',b'\n'):break
                    if not line:raise EOFError('incomplete CONNECT headers')
                s.sendall((token+'\n').encode('ascii'))
                s.settimeout(limit())
                raw=f.readline(2048)
                if not raw:raise EOFError('empty tunnel')
                marker,target,echo=raw.decode('ascii').strip().split(' ')
                arrival=events.get_nowait()
                meta['arrival']=arrival==(token,marker,target)
                meta['nonceSHA256']=sha(token.encode())
        return {**meta,'host':host,'expected':expected,'actual':marker,'mock_target':target,'nonce_match':echo==token,'elapsed_ms':round((time.perf_counter()-t0)*1000,3),'pass':meta['arrival'] and marker==expected and target.lower()==host.lower()+':443' and echo==token}
    except Exception as e:return {**meta,'transient':isinstance(e,(ConnectionResetError,EOFError)) and events.empty(),'host':host,'expected':expected,'error':type(e).__name__+': '+str(e),'pass':False}
def readiness(probe,deadline,clock=time.monotonic):
    """Only empty/reset during initialization may remain pending. No business retries."""
    probes=[]; consecutive=0
    out={'pass':False,'probes':probes,'deadline':deadline}
    while clock()<deadline:
        pair=True
        for side in (0,1):
            if clock()>=deadline:return out
            rec=probe(side)
            probes.append(rec)
            if clock()>=deadline:return out
            if rec['pass']:
                out.setdefault('firstSuccess',clock())
            else:
                if not rec.get('transient'):return out
                pair=False
        consecutive=consecutive+1 if pair else 0
        if consecutive==2:
            out.update(ready=clock())
            out['pass']=out['ready']<deadline
            return out
    return out

def data_gate(port,events,hosts,cache,digest,log,begin,seconds):
    now=time.monotonic()
    def check(side):
        row=route(port,events,hosts[side][0],('MARK-HIT','MARK-MISS')[side],begin+seconds)
        if row['pass']:
            needle="127.0.0.1:%d --> %s:443 "%(row['sourcePort'],row['host'])
            row['logMatch']=any(needle in line and 'using '+row['expected'] in line for line in log.read_text(errors='replace').splitlines())
            row['pass']=row['logMatch']
        return row
    meta={'started':begin,'countReady':now,'cacheVerified':cache.is_file() and sha(cache.read_bytes())==digest}
    if not meta['cacheVerified']:return dict(meta,probes=[],**{'pass':False})
    return meta|readiness(check,begin+seconds)

def post_ready_ok(result):
    return (all(x['pass'] for group in ('cases','updates','warmOffline','warmRecovered','afterUpdate') for x in result[group])
            and result['match_benchmark']['passed']==result['match_benchmark']['runs']
            and result['warm_restart']['pass'])

def cpu(pid):
    try:
        vals=pathlib.Path(f'/proc/{pid}/stat').read_text().split(') ',1)[1].split()
        return (int(vals[11])+int(vals[12]))/os.sysconf('SC_CLK_TCK')
    except (OSError,ValueError,IndexError):return None
def update(cport,secret):
    try:code,body=api(cport,secret,'PUT','/providers/rules/target');return {'status':code,'response':body}
    except urllib.error.HTTPError as e:return {'status':e.code,'error':e.read(1024).decode(errors='replace')}
    except Exception as e:return {'error':type(e).__name__+': '+str(e)}
def one(core,root,blob,name,behavior,expected,log,cases,poll=.1):
    events=queue.Queue()
    with server(Fixture,data=blob,mode='503',requests=[]) as fixture,server(MockUpstream,events=events,marker='MARK-HIT') as hit,server(MockUpstream,events=events,marker='MARK-MISS') as miss:
        cport,mport=port(),port()
        while mport==cport:mport=port()
        secret=secrets.token_hex(16)
        cfg=config(cport,mport,fixture.server_port,hit.server_port,miss.server_port,behavior,secret)
        cold=root/'cold';cold.mkdir()
        with start(core,cold,cfg,log) as p:
            false_ready,obs,elapsed=await_count(p,cport,secret,expected,seconds=3)
            path=cold/'providers/target.yaml'
            offline={'unexpected_ready':false_ready,'observed':obs,'elapsed_s':elapsed,'core_exit':p.poll(),'cache_exists':path.exists(),'cache_sha256':sha(path.read_bytes()) if path.is_file() else None,'fixture_503_requests':fixture.requests.count('503')}
        fixture.mode='ok'
        healthy=root/'healthy';healthy.mkdir()
        cache=healthy/'providers/target.yaml'
        begin=time.monotonic()
        with start(core,healthy,cfg,log) as p:
            ok,obs,elapsed=await_count(p,cport,secret,expected,seconds=25-(time.monotonic()-begin),poll=poll)
            result={'cold_offline':offline,'cold_recovery':{'pass':ok,'observed':obs,'seconds':elapsed,'rss':rss(p.pid),'cpu_seconds':cpu(p.pid)},'cases':[],'updates':[]}
            if not ok:return result|{'pass':False,'reason':'isolated native provider did not report exact count'}
            result['coldGate']=data_gate(mport,events,cases,cache,sha(blob),log,begin,25)
            if not result['coldGate']['pass']:return result|{'pass':False,'reason':'cold readiness'}
            for wanted,hosts in [(True,cases[0]),(False,cases[1])]:
                for host in hosts:result['cases'].append(route(mport,events,host,'MARK-HIT' if wanted else 'MARK-MISS'))
            # Include a bounded repeated match benchmark for all sets, especially large lists.
            vals=[];c0=cpu(p.pid)
            for i in range(12 if expected>1000 else 4):
                host=cases[i%2][i%len(cases[i%2])]
                vals.append(route(mport,events,host,'MARK-HIT' if i%2==0 else 'MARK-MISS'))
            c1=cpu(p.pid)
            valid=[v['elapsed_ms'] for v in vals if 'elapsed_ms' in v]
            result['match_benchmark']={'cases':vals,'runs':len(vals),'passed':sum(v['pass'] for v in vals),'min_ms':min(valid) if valid else None,'mean_ms':sum(valid)/len(valid) if valid else None,'max_ms':max(valid) if valid else None,'cpu_seconds':c1-c0 if c0 is not None and c1 is not None else None,'rss':rss(p.pid),'note':'controlled loopback CONNECT routing + mock response, not network performance'}
            before=sha(cache.read_bytes()) if cache.is_file() else None
            for mode in ('503','truncated','ok'):
                fixture.mode=mode;response=update(cport,secret)
                ok2,obs2,seconds=await_count(p,cport,secret,expected,seconds=8)
                after=sha(cache.read_bytes()) if cache.is_file() else None
                result['updates'].append({'mode':mode,'response':response,'count':obs2,'seconds':seconds,'cache_before':before,'cache_after':after,'pass':ok2 and after==before and before==sha(blob) and (response.get('status',500)>=400 if mode!='ok' else response.get('status',500)<300)})
            result['afterUpdate']=[route(mport,events,cases[i][0],marker) for i,marker in enumerate(('MARK-HIT','MARK-MISS'))]
        # True warm restart: same isolated cache, server unavailable; then recover via update.
        fixture.mode='503'
        begin=time.monotonic()
        with start(core,healthy,cfg,log) as p:
            ok3,obs3,elapsed3=await_count(p,cport,secret,expected,seconds=15-(time.monotonic()-begin),poll=poll)
            result['warmGate']=data_gate(mport,events,cases,cache,sha(blob),log,begin,15) if ok3 else {'pass':False}
            if not result['warmGate']['pass']:return result|{'pass':False,'reason':'warm readiness'}
            result['warmOffline']=[route(mport,events,cases[i][0],marker) for i,marker in enumerate(('MARK-HIT','MARK-MISS'))]
            fixture.mode='ok'
            response=update(cport,secret)
            ok4,obs4,elapsed4=await_count(p,cport,secret,expected,seconds=10)
            after=sha(cache.read_bytes()) if cache.is_file() else None
            result['warmRecovered']=[route(mport,events,cases[i][0],marker) for i,marker in enumerate(('MARK-HIT','MARK-MISS'))]
            result['warm_restart']={'offline_pass':ok3,'offline_count':obs3,'offline_seconds':elapsed3,'recovered_count':obs4,'recovery_seconds':elapsed4,'update':response,'cache_sha256':after,'pass':ok3 and ok4 and after==sha(blob) and response.get('status',500)<300}
        result['fixture_requests']=fixture.requests
        result['pass']=not false_ready and offline['fixture_503_requests']>0 and offline['cache_sha256']!=sha(blob) and ok and post_ready_ok(result)
        return result
def main(args):
    raw_manifest=(args.artifact/'TEST-MANIFEST.json').read_bytes()
    m=json.loads(raw_manifest)
    if args.mode=='original':
        assert sha(raw_manifest)=='3ccad9ef72ae2c5e896675ebf7dfb3786ee54f313bbf5dc5537dfa49eaf0fe76'
        assert m['source']==SOURCE
        files={x['path']:x for x in m['files']}
        spec=EXPECTED;cases=CASES;source=SOURCE;candidate=CANDIDATE
    else:
        source=m['source'];assert source==args.source=='f1ead11582b3b76fc6513bac615598bac50d2ca9'
        candidate='56613e930ed9f8c492a70cb6b3c6f5cfb792f67d'
        assert sha(raw_manifest)=='a88980491b78e5f46cca86c235bc9aef0ab7cd5b6415d30ceffef06020f6a104'
        files={x['path']:x for x in m['files']};spec={D['revision']['id']:D['revision']['count']};cases={D['revision']['id']:D['revision']['cases']}
    for name,count in spec.items():
        for f in ('classical','domain'):
            path=f'mihomo/{f}/{name}.yaml';b=(args.artifact/path).read_bytes();v=files[path]
            assert (len(b),sha(b),count)==(v.get('size',v.get('bytes')),v['sha256'],v['count']),path
    if args.dry_run:
        assert config(1234,1235,1236,1237,1238,'domain','dry')['rules']==['IP-CIDR,127.0.0.1/32,DIRECT,no-resolve','RULE-SET,target,MARK-HIT','MATCH,MARK-MISS']
        print('DRY RUN: input checks',2*len(spec),'NO NATIVE EXECUTION');return
    if not args.core_gz:raise SystemExit('--core-gz required; no alternative binary substituted')
    raw=args.core_gz.read_bytes();assert sha(raw)==PIN,'pinned official gzip SHA-256 mismatch'
    args.out.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='cgc-mihomo-single-') as d:
        core=pathlib.Path(d)/'mihomo';core.write_bytes(gzip.decompress(raw));core.chmod(0o700)
        version=subprocess.check_output([str(core),'-v'],text=True,timeout=10);assert VERSION in version,version
        results=[]
        for name,count in spec.items():
            for f in ('classical','domain'):
                path=f'mihomo/{f}/{name}.yaml';b=(args.artifact/path).read_bytes()
                root=pathlib.Path(d)/(name+'-'+f);root.mkdir()
                try:rec=one(core,root,b,name,f,count,args.out/(name+'-'+f+'.log'),cases[name])
                except Exception as exc:rec={'pass':False,'exception':type(exc).__name__+': '+str(exc)}
                results.append({'path':path,'expected':count,'sha256':sha(b),**rec})
                (args.out/'native-results.json').write_text(json.dumps({'mode':args.mode,'source':source,'candidate':candidate,'manifest_sha256':sha(raw_manifest),'core_version':version,'core_gzip_sha256':PIN,'results':results},indent=2)+'\n')
                print(path,'count',count,'pass',rec['pass'],'ready',rec.get('cold_recovery',{}),'perf',rec.get('match_benchmark',{}),flush=True)
                if not rec['pass']:print('FAIL detail',json.dumps(rec,ensure_ascii=False)[:6000],flush=True)
        print('NATIVE-SUMMARY',args.mode,sum(x['pass'] for x in results),'/',len(results),flush=True)
        if not all(x['pass'] for x in results):raise SystemExit('native gate did not pass all cases; preserve evidence')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--artifact',type=pathlib.Path,required=True);p.add_argument('--core-gz',type=pathlib.Path);p.add_argument('--out',type=pathlib.Path);p.add_argument('--dry-run',action='store_true');p.add_argument('--mode',choices=['original','revision'],default='original');p.add_argument('--source');a=p.parse_args()
    if not a.dry_run and not a.out:p.error('--out required for native run')
    main(a)
