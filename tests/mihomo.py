"""Load each YAML provider with a local mihomo executable, without starting a proxy."""
import time,sys,subprocess,shutil,json,tempfile,re,os
from pathlib import Path as P
core=P(sys.argv[1]).resolve()
print(subprocess.check_output([core,'-v'],text=True))
with tempfile.TemporaryDirectory() as tmp:
    root=P(tmp)
    if os.environ.get('CGC_TEST_ASN_DB'):
        shutil.copyfile(os.environ['CGC_TEST_ASN_DB'],root/'ASN.mmdb')
    shutil.copytree('dist/mihomo',root/'lists')
    files=sorted((root/'lists').rglob('*.yaml'))
    manifest=json.load(open('dist/manifest.json'))['files']
    expected={p for p in manifest if p.startswith('mihomo/')}
    actual={'mihomo/'+p.relative_to(root/'lists').as_posix() for p in files}
    if not files or actual!=expected:raise ValueError('provider inventory mismatch')
    for p in files:
        rel='mihomo/'+p.relative_to(root/'lists').as_posix()
        canonical=manifest.get(manifest[rel].get('aliasOf',rel),{})
        if canonical.get('client')!='mihomo' or canonical.get('format')!=p.parent.name:
            raise ValueError(('provider behavior differs from canonical format',rel))
    for start in range(0,len(files),32):
        batch=files[start:start+32]
        provider={f'p{i}':dict(type='file',behavior=p.parent.name,path=str(p.relative_to(root))) for i,p in enumerate(batch)}
        cfg={'rule-providers':provider,'rules':[f'RULE-SET,{k},DIRECT' for k in provider]+['MATCH,REJECT']}
        (root/'config.yaml').write_text(json.dumps(cfg))
        r=subprocess.run([core,'-d',root,'-t'],capture_output=True,text=True,timeout=40)
        log=r.stdout+r.stderr
        if r.returncode or re.search(r'level=(error|fatal|warning)|failed|invalid',log,re.I):raise RuntimeError(log[-1300:])
        if "--config-only" in sys.argv:continue
        sock=root/'ctl.sock'
        sock.unlink(missing_ok=True)
        with subprocess.Popen([core,'-d',root,'-ext-ctl-unix',sock],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL) as proc:
            try:
                for _ in range(80):
                    time.sleep(.075)
                    if proc.poll()!=None:raise RuntimeError('core exited')
                    if not sock.exists():continue
                    response=subprocess.run(['curl','-fsS','--max-time','3','--unix-socket',sock,'http://localhost/providers/rules'],capture_output=True)
                    if response.returncode:continue
                    providers=json.loads(response.stdout)['providers']
                    if len(providers)>=len(batch) and all(d.get('ruleCount',0)>0 for d in providers.values()):break
                else:raise ValueError(('initialization timeout',sock.exists(),response.stderr[:140] if 'response' in locals() else '',(len(providers),list(providers.items())[:1]) if 'providers' in locals() else ''))
                for i,p in enumerate(batch):
                    expected_count=len(p.read_text().splitlines())-1
                    if providers[f'p{i}']['ruleCount']!=expected_count:raise ValueError((p,expected_count,providers[f'p{i}']))
            finally:
                proc.terminate()
                proc.wait(timeout=5)
    if '--config-only' not in sys.argv:print('runtime ruleCount matches manifest')
    print('mihomo -t: clean configuration,',len(files),'file providers')
