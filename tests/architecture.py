"""Offline release invariant and monitoring regressions."""
import copy,json,sys,unittest,tempfile,os,subprocess,hashlib
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,'.')
sys.path.insert(0,'build')
import promotion,verify,upstream,metrics

class Architecture(unittest.TestCase):
    def test_retirement_scope(self):
        before=dict(files={'a':{},'b':{}},services={'x':{},'y':{}},source='old')
        now=copy.deepcopy(before)
        digest=promotion.retirement_digest
        self.assertFalse(digest(before,now))
        del now['files']['a']
        first=digest(before,now)
        self.assertEqual(len(first),64)
        del now['services']['x']
        second=digest(before,now)
        self.assertNotEqual(first,second)
        now['source']='different'
        self.assertNotEqual(second,digest(before,now))

    def test_observe_does_not_approve(self):
        def result(name,args):
            return dict(source=name,status=int(name=='bulk'),fingerprint='deadbeef',evidence=[],
                        signals=[dict(kind='drift',item='bulk',reason='new bytes')] if name=='bulk' else [])
        start=os.getcwd()
        with tempfile.TemporaryDirectory() as tmp,patch.object(upstream,'inspect',side_effect=result),patch.dict(os.environ,{'GITHUB_STEP_SUMMARY':''}):
            try:
                os.chdir(tmp)
                for args,status in [(['--observe'],0),([],1)]:
                    with patch.object(sys,'argv',['upstream',*args]):
                        self.assertEqual(upstream.main(),status)
                    report=json.loads(Path('.audit/upstream/checks.json').read_bytes())
                    self.assertTrue(report['complete'])
                    self.assertEqual(len(report['checks']),7)
                def unclassified(name,args):
                    return dict(result(name,args),signals=[])
                with patch.object(upstream,'inspect',side_effect=unclassified),patch.object(sys,'argv',['upstream','--observe']):
                    self.assertEqual(upstream.main(),1)
            finally:
                os.chdir(start)

    def test_network_dependency_proof(self):
        import source_gate as gate
        raw=b'203.0.113.0/24\n'
        def snapshot(version,data):
            return {'cn-bgp-ip':dict(path=gate.BGP_DATA,version=version,
                    url='https://raw.githubusercontent.com/gaoyifan/china-operator-ip/'+version+'/china46.txt',
                    sha256=hashlib.sha256(data).hexdigest(),selection='all',license='MIT'),
                    'other':dict(selection='all')}
        old=snapshot('a'*40,b'old')
        new=snapshot('b'*40,raw)
        self.assertTrue(gate.bgp_rotation(old,new,old,raw))
        self.assertFalse(gate.bgp_rotation(old,new,old,b'wrong'))
        for field in ('url','license','selection','path','sha256','version'):
            bad=copy.deepcopy(new)
            bad['cn-bgp-ip'][field]='unexpected'
            self.assertFalse(gate.bgp_rotation(old,bad,old,raw))
        bad=copy.deepcopy(new)
        bad['other']['selection']='changed'
        self.assertFalse(gate.bgp_rotation(old,bad,old,raw))
        paths=[gate.NETWORK_LOCK,gate.BGP_DATA]
        self.assertFalse(gate.independent_network('old','new',paths+['sources/compat/lock.json']))
        self.assertFalse(gate.independent_network('old','new',paths[:1]))
        with patch.object(gate,'ensure_commit'),patch.object(gate,'git',return_value='build/compat.py'):
            self.assertFalse(gate.independent_network('old','new',paths))
        for family in ('compat','geox'):
            row=dict(source=family,status=1,evidence=[],signals=[dict(kind='critical')])
            self.assertEqual(gate.decide(row,{'network'})[0],'block')
            row['signals']=[dict(kind='drift')]
            self.assertEqual(gate.decide(row,{'network'})[0],'retain')
            self.assertEqual(gate.decide(row,{'network',family})[0],'block')

    def test_bulk_dependency_proof(self):
        import gzip
        import source_gate as gate
        from build.compat import semantic
        def fixture(commit,domain,version):
            raw=(f'# Number of entries: 1\n# Version: {version}\n# Syntax: Domains (without subdomains)\n{domain}\n').encode()
            base='https://raw.githubusercontent.com/hagezi/dns-blocklists/'
            sha=hashlib.sha256(raw).hexdigest()
            bulk=dict(id='ads-hagezi-light',project='hagezi/dns-blocklists',license='GPL-3.0',
                      commit=commit,version=version,count=1,sha256=sha,
                      sourceUrl=base+commit+'/wildcard/light-onlydomains.txt',
                      licenseSourceUrl=base+commit+'/LICENSE',licenseSha256='a'*64,
                      liveUrl=base+'main/wildcard/light-onlydomains.txt',licenseUrl=base+'main/LICENSE')
            alias=dict(project=bulk['project'],pinnedExact=True,ruleType='DOMAIN-SET',
                       reusePath='Surge/domain/ads-hagezi-light.list',outputPath='Surge/domain/ads-hagezi-light.list',
                       count=1,liveUrl=bulk['liveUrl'],sourceUrl=bulk['sourceUrl'],sourceRevision=commit,sha256=sha,
                       selectorSha256=hashlib.sha256((domain+'\n').encode()).hexdigest(),
                       semanticSha256=semantic([('DOMAIN',domain,())]),types={'DOMAIN-SET':1})
            return bulk,{gate.BULK_ALIAS:alias,'other':dict(unchanged=True)},raw
        old,oc,orr=fixture('a'*40,'old.example','1')
        new,nc,nrr=fixture('b'*40,'new.example','2')
        args=[old,new,oc,nc,orr,nrr,set()]
        self.assertTrue(gate.bulk_rotation(*args))
        for field in ('sourceUrl','licenseSourceUrl','licenseSha256','commit','version','count','sha256','license'):
            bad=copy.deepcopy(new);bad[field]='invalid'
            self.assertFalse(gate.bulk_rotation(old,bad,oc,nc,orr,nrr,set()),field)
        for field in ('reusePath','outputPath','project','sourceRevision','selectorSha256','semanticSha256','types','pinnedExact'):
            bad=copy.deepcopy(nc);bad[gate.BULK_ALIAS][field]='invalid'
            self.assertFalse(gate.bulk_rotation(old,new,oc,bad,orr,nrr,set()),field)
        bad=copy.deepcopy(nc);bad['other']['unchanged']=False
        self.assertFalse(gate.bulk_rotation(old,new,oc,bad,orr,nrr,set()))
        self.assertFalse(gate.bulk_rotation(old,new,oc,nc,orr,nrr,{'new.example'}))
        self.assertFalse(gate.bulk_rotation(old,new,oc,nc,orr,b'wrong',set()))
        self.assertFalse(gate.independent_bulk('old','new',[gate.BULK_LOCK]))
        for family in ('compat','geox'):
            row=dict(source=family,status=1,evidence=[],signals=[dict(kind='critical')])
            self.assertEqual(gate.decide(row,{'bulk'})[0],'block')
            row['signals']=[dict(kind='drift')]
            self.assertEqual(gate.decide(row,{'bulk'})[0],'retain')
            self.assertEqual(gate.decide(row,{'bulk',family})[0],'block')
        self.assertEqual(gate.decide(dict(source='bulk',status=1,evidence=[],signals=[dict(kind='drift')]),{'bulk'})[0],'block')
        start=os.getcwd()
        def git(*args):return subprocess.check_output(['git',*args],text=True).strip()
        def write(b,c,r):
            Path(gate.BULK_LOCK).write_text(json.dumps(b))
            Path(gate.COMPAT_LOCK).write_text(json.dumps(c))
            Path(gate.BULK_DATA).write_bytes(gzip.compress(r,mtime=0))
        with tempfile.TemporaryDirectory() as tmp:
            try:
                os.chdir(tmp);git('init','-q');git('config','user.name','Test');git('config','user.email','test@example.org')
                for directory in ('sources/bulk','sources/compat','overrides','build'):
                    Path(directory).mkdir(parents=True,exist_ok=True)
                Path('overrides/protect.txt').write_text('protected.example\n')
                Path('overrides/evidence.json').write_text(json.dumps({'@hagezi-light':['https://example.org/'],'@ordinary':['https://example.com/']}))
                # Exercise the same direct-script entry point used by CI, with
                # independent offline checker stubs and a real committed source graph.
                for name in ('upstream.py','source_gate.py','source_signals.py','bulk.py','compat.py','compile.py','verify.py'):
                    Path('build',name).write_bytes((Path(start)/'build'/name).read_bytes())
                for name in ('monitor','network_watch','bulk_watch','native_watch','compat_watch','geox_watch'):
                    Path('build',name+'.py').write_text('print("offline fixture")\n')
                Path('tests').mkdir()
                Path('tests/region_source.py').write_text('print("offline fixture")\n')
                write(old,oc,orr);git('add','.');git('commit','-qm','prior')
                anchor=git('rev-parse','HEAD')
                src=Path('build/source_gate.py')
                src.write_text(src.read_text().replace(gate.BULK_GRAPH,anchor))
                Path('manifest.json').write_text(json.dumps({'source':anchor}))
                git('add','build/source_gate.py','manifest.json');git('commit','-qm','fixture published receipt')
                prior=git('rev-parse','HEAD')
                with patch.object(gate,'BULK_GRAPH',anchor):
                    write(new,nc,nrr);git('add','sources');git('commit','-qm','rotate');head=git('rev-parse','HEAD')
                    self.assertTrue(gate.independent_bulk(anchor,head,gate.BULK_PATHS))
                    result=subprocess.run([sys.executable,'-E','build/upstream.py','--prior-stable',prior],
                                          capture_output=True,text=True,timeout=30)
                    self.assertEqual(result.returncode,0,result.stdout+result.stderr)
                    report=json.loads(Path('.audit/upstream/checks.json').read_text())
                    self.assertEqual(report['baseline']['changedFamilies'],['bulk'])
                    self.assertEqual(report['baseline']['dependencyProof'],anchor)
                    self.assertTrue(report['releaseGatePassed'])

                    Path('overrides/evidence.json').write_text(json.dumps({'@hagezi-light':['https://example.org/'],'@ordinary':['https://example.net/']}))
                    git('add','overrides');git('commit','-qm','unrelated reference');self.assertTrue(gate.independent_bulk(anchor,git('rev-parse','HEAD'),gate.BULK_PATHS))
                    Path('overrides/evidence.json').write_text(json.dumps({'@hagezi-light':['https://changed.example/'],'@ordinary':['https://example.net/']}))
                    git('add','overrides');git('commit','-qm','changed proof');self.assertFalse(gate.independent_bulk(anchor,git('rev-parse','HEAD'),gate.BULK_PATHS))
                    Path('build/new_consumer.py').write_text('# new consumer');git('add','build');git('commit','-qm','new consumer')
                    self.assertFalse(gate.independent_bulk(anchor,git('rev-parse','HEAD'),gate.BULK_PATHS))
            finally:os.chdir(start)

    def test_approved_mirror_tree_is_exact(self):
        import source_gate as gate
        start=os.getcwd()
        def git(*args):return subprocess.check_output(['git',*args],text=True).strip()
        def commit(message):
            git('add','.');git('commit','-qm',message);return git('rev-parse','HEAD')
        with tempfile.TemporaryDirectory() as tmp:
            try:
                os.chdir(tmp);git('init','-q');git('config','user.name','Test');git('config','user.email','test@example.org')
                for name in gate.MIRROR_APPROVED_DIFF:
                    p=Path(name);p.parent.mkdir(parents=True,exist_ok=True);p.write_text('published '+name)
                for name in ('overrides/protect.txt','rules/services.tsv','profiles/overlaps.json',
                             'sources/compat/geox-primary.json','sources/compat/geox-selection.json.gz',
                             'sources/compat/snapshot.json.gz','build/compile.py','LICENSE','VERSION','.github/workflows/check.yml'):
                    p=Path(name);p.parent.mkdir(parents=True,exist_ok=True);p.write_text('protected '+name)
                old=commit('published source')
                for name in gate.MIRROR_APPROVED_DIFF:Path(name).write_text('approved '+name)
                approved=commit('approved migration')
                for name in gate.MIRROR_PROOF_DIFF:Path(name).write_text('reviewed proof '+name)
                candidate=commit('proof candidate')
                with patch.object(gate,'BULK_GRAPH',old),patch.object(gate,'MIRROR_APPROVED',approved):
                    self.assertTrue(gate.mirror_tree(old,candidate,gate.MIRROR_PRIOR,gate.MIRROR_PATHS))
                    self.assertFalse(gate.mirror_tree(old,candidate,'a'*40,gate.MIRROR_PATHS))
                    for path in sorted(gate.MIRROR_PATHS | {'overrides/protect.txt','rules/services.tsv',
                            'profiles/overlaps.json','sources/compat/geox-primary.json','sources/compat/geox-selection.json.gz',
                            'sources/compat/snapshot.json.gz','build/compile.py','LICENSE','VERSION','.github/workflows/check.yml',
                            'build/unreviewed.py'}):
                        Path(path).write_text('unexpected change or spoofed URL')
                        bad=commit('invalid graph '+path)
                        self.assertFalse(gate.mirror_tree(old,bad,gate.MIRROR_PRIOR,gate.MIRROR_PATHS),path)
                        git('reset','--hard',candidate)
                    Path(gate.BULK_LOCK).write_text('dirty')
                    self.assertFalse(gate.mirror_tree(old,candidate,gate.MIRROR_PRIOR,gate.MIRROR_PATHS))
            finally:os.chdir(start)

    def test_approved_mirror_live_fixed_evidence(self):
        import source_gate as gate
        fixed=gate.MIRROR_ROOT+gate.MIRROR_REV+'/'
        live=gate.MIRROR_ROOT+'main/'
        previous=gate.MIRROR_ROOT+gate.MIRROR_PREVIOUS+'/'
        data={}
        for base in (fixed,live):
            data.update({base+gate.MIRROR_DATA:b'exact domains',base+'LICENSE':b'GPL-3.0',
                         base+'README.md':b'GitHub suspended; official mirror https://gitlab.com/hagezi/mirror',
                         base+'sources.md':b'reviewed upstream dependency list'})
        data[previous+'sources.md']=data[fixed+'sources.md']
        requests={url:hashlib.sha256(raw).hexdigest() for url,raw in data.items()}
        self.assertEqual(len(gate.mirror_online(requests,fixed,live,data.__getitem__)),9)
        for url in data:
            bad=dict(data);bad[url]+=b' changed'
            with self.assertRaises(ValueError,msg=url):gate.mirror_online(requests,fixed,live,bad.__getitem__)
            bad=dict(data);del bad[url]
            with self.assertRaises(KeyError,msg=url):gate.mirror_online(requests,fixed,live,bad.__getitem__)
        # Equal but modified dependency docs cannot redefine the approved graph.
        bad={url:(b'changed graph' if url.endswith('sources.md') else raw) for url,raw in data.items()}
        with self.assertRaises(ValueError):gate.mirror_online(requests,fixed,live,bad.__getitem__)
        fake=b'GitHub suspended; https://gitlab.com/hagezi/mirror.evil.example'
        # Even matching bytes need the exact approved digest, never a host-prefix whitelist.
        bad=dict(data);bad[fixed+'README.md']=fake
        with self.assertRaises(ValueError):gate.mirror_online(requests,fixed,live,bad.__getitem__)

    def test_approved_mirror_only_retains_attributed_drift(self):
        import source_gate as gate
        reg=json.loads(Path(gate.COMPAT_LOCK).read_text())
        geo=json.loads(Path('sources/compat/geox-primary.json').read_text())
        k=next(k for k in reg if k!=gate.BULK_ALIAS)
        g=next(iter(geo['geosite']['comparison']))
        def row(name,item,before):
            return dict(source=name,status=1,evidence=[],signals=[dict(kind='drift',item=item,reason='changed',
                        code='scope-change',details=dict(before=before,after='f'*64))],confirmed=[])
        compat=row('compat',k,reg[k]['sha256'])
        compat['confirmed']=[[gate.BULK_ALIAS,'data'],[gate.BULK_ALIAS,'availability'],
                 [gate.MIRROR_PROJECT+'/documentation','authority'],[gate.MIRROR_PROJECT+'/license','authority']]
        geox=row('geox',g,geo['geosite']['comparison'][g]['selectorSha256'])
        queue=[dict(source=n,status=0,evidence=[],signals=[]) for n in gate.FAMILIES-{'compat','geox'}]+[compat,geox]
        bulk=next(r for r in queue if r['source']=='bulk')
        bulk['confirmed']=[['hagezi','data'],['hagezi','availability']]+[
            [item,area] for item in ('hagezi/pin','hagezi/license','hagezi/license-pin')
            for area in ('authority','availability')]
        context=dict(changedFamilies=['bulk'],migrationProof={'approved':gate.MIRROR_APPROVED})
        result=gate.decisions(queue,context)
        self.assertEqual(result['compat']['state'],'retain');self.assertEqual(result['geox']['state'],'retain')
        self.assertEqual(result['bulk']['state'],'pass')
        bad=copy.deepcopy(queue);next(r for r in bad if r['source']=='bulk')['confirmed']=[]
        self.assertEqual(gate.decisions(bad,context)['bulk']['state'],'block')
        for name in ('compat','geox'):
            pos=next(i for i,r in enumerate(queue) if r['source']==name)
            for delta in ({'kind':'critical'},{'item':gate.BULK_ALIAS},{'item':'unknown'},
                          {'code':'unknown'},{'code':'availability'},{'details':{'before':'e'*64,'after':'f'*64}},
                          {'details':{'before':queue[pos]['signals'][0]['details']['before'],'after':'missing'}}):
                bad=copy.deepcopy(queue);bad[pos]['signals'][0].update(delta)
                self.assertEqual(gate.decisions(bad,context)[name]['state'],'block',delta)
            for delta in ({'invalidSignals':True},{'status':124},{'evidence':['Traceback (most recent call last)']},
                          {'status':0},{'signals':[]}):
                bad=copy.deepcopy(queue);bad[pos].update(delta)
                self.assertEqual(gate.decisions(bad,context)[name]['state'],'block',delta)
        bad=copy.deepcopy(queue);next(r for r in bad if r['source']=='compat')['confirmed']=[]
        self.assertEqual(gate.decisions(bad,context)['compat']['state'],'block')
        self.assertEqual(gate.decisions(queue,dict(changedFamilies=['bulk','compat','geox'],
                         migrationProofError='digest mismatch'))['bulk']['state'],'block')
        regional=next(r for r in queue if r['source']=='regional')
        regional.update(status=1,signals=[dict(kind='drift',code='change')])
        self.assertEqual(gate.decisions(queue,context)['regional']['state'],'block')

    def test_source_decisions(self):
        from source_gate import decide
        for kind in ('drift','temporary'):
            row=dict(source='bulk',status=1,evidence=[],signals=[dict(kind=kind,item='source',reason='changed')])
            self.assertEqual(decide(row,[])[0],'retain')
            self.assertEqual(decide(row,['bulk'])[0],'block')
            self.assertEqual(decide(dict(row,source='regional'),[])[0],'block')
            self.assertEqual(decide(dict(row,status=0),[])[0],'block')
        for row in [
            dict(source='bulk',status=1,evidence=[],signals=[dict(kind='critical',item='license',reason='changed')]),
            dict(source='bulk',status=1,evidence=[],signals=[]),
            dict(source='bulk',status=124,evidence=[],signals=[]),
            dict(source='bulk',status=0,evidence=[],invalidSignals=True),
            dict(source='bulk',status=1,evidence=['Traceback (most recent call last)'],
                 signals=[dict(kind='drift',item='x',reason='changed')])]:
            self.assertEqual(decide(row,[])[0],'block')
        self.assertEqual(decide(dict(source='bulk',status=0,evidence=[]),['bulk'])[0],'pass')

    def test_scope_bound_to_stable_manifest(self):
        import source_gate
        start=os.getcwd()
        def git(*args):return subprocess.check_output(['git',*args],text=True).strip()
        with tempfile.TemporaryDirectory() as tmp:
            try:
                os.chdir(tmp);git('init','-q')
                git('config','user.name','Test');git('config','user.email','test@example.org')
                Path('sources').mkdir();Path('sources/lock.json').write_text('old')
                git('add','.');git('commit','-qm','old source')
                old=git('rev-parse','HEAD')
                Path('manifest.json').write_text(json.dumps(dict(source=old)))
                git('add','.');git('commit','-qm','published')
                prior=git('rev-parse','HEAD')
                Path('README.md').write_text('new docs');git('add','.');git('commit','-qm','docs')
                self.assertEqual(source_gate.baseline(prior)['changedFamilies'],[])
                Path('sources/lock.json').write_text('new')
                with self.assertRaisesRegex(ValueError,'clean committed'):
                    source_gate.baseline(prior)
                git('add','.');git('commit','-qm','changed lock')
                Path('README.md').write_text('unrelated docs')
                self.assertEqual(source_gate.baseline(prior)['changedFamilies'],['v2fly'])
                self.assertEqual(source_gate.baseline(prior)['priorSource'],old)
                Path('sources/unknown').write_text('new')
                git('add','sources');git('commit','-qm','unknown source')
                self.assertEqual(set(source_gate.baseline(prior)['changedFamilies']),source_gate.FAMILIES)
            finally:os.chdir(start)

    def test_pinned_source_evidence(self):
        import source_gate
        url='https://raw.githubusercontent.com/example/source/'+'a'*40+'/data'
        good=b'expected'
        with patch.object(source_gate,'pinned_requests',return_value=[(url,hashlib.sha256(good).hexdigest())]):
            self.assertEqual(source_gate.verify_new_pins('network',lambda _:good),1)
            with self.assertRaisesRegex(ValueError,'digest mismatch'):
                source_gate.verify_new_pins('network',lambda _:b'different')

    def test_structured_source_observation(self):
        import source_signals
        from urllib.error import HTTPError
        from contextlib import redirect_stdout
        import io
        buf=io.StringIO()
        def fail(code):
            def f(_):raise HTTPError('https://example.org',code,'error',{},None)
            return f
        with redirect_stdout(buf):
            self.assertFalse(source_signals.authority(fail(503),'url','a'*64,'license'))
            self.assertFalse(source_signals.authority(fail(404),'url','a'*64,'license'))
            self.assertFalse(source_signals.authority(lambda _:b'modified','url','a'*64,'license'))
        self.assertEqual([json.loads(x.removeprefix(source_signals.PREFIX))['kind'] for x in buf.getvalue().splitlines()],
                         ['temporary','critical','critical'])
        fake=subprocess.CompletedProcess([],1,buf.getvalue(),'')
        with patch.object(upstream.subprocess,'run',return_value=fake),redirect_stdout(io.StringIO()):
            self.assertEqual(len(upstream.inspect('compat',[])['signals']),3)

    def test_hagezi_documentation_counts_only(self):
        from build.compat_watch import source_documentation
        raw=b'| 123 | [Link](https://cdn.jsdelivr.net/gh/hagezi/dns-blocklists@latest/wildcard/light.txt) |\nLicense terms unchanged\n'
        row=dict(repository='https://github.com/hagezi/dns-blocklists',documentationLiveUrl='live',
                 documentation='pin',documentationSha256=hashlib.sha256(raw).hexdigest())
        for candidate,expected in [
            (raw.replace(b'123',b'456'),'cosmetic only'),
            (raw.replace(b'License terms unchanged',b'Redistribution prohibited'),'provenance or licensing text changed'),
            (raw.replace(b'light.txt',b'other.txt'),'provenance or licensing text changed'),
            (raw.replace(b'123',b'456')+b'New terms\n','provenance or licensing text changed')]:
            self.assertEqual(source_documentation(row,lambda u:raw if u=='pin' else candidate),expected)
        self.assertEqual(source_documentation(row,lambda u:b'incorrect pinned' if u=='pin' else raw+b'new'),
                         'pinned documentation hash mismatch')

    def test_hagezi_mirror_documentation_counts_only(self):
        from build.compat_watch import source_documentation
        raw=b'| 101841 | [Link](https://gitlab.com/hagezi/mirror/-/raw/main/dns-blocklists/wildcard/light-onlydomains.txt) |\nLicense GPL-3.0\n'
        row=dict(repository='https://gitlab.com/hagezi/mirror',documentationLiveUrl='live',
                 documentation='pin',documentationSha256=hashlib.sha256(raw).hexdigest())
        for candidate,expected in [
            (raw.replace(b'101841',b'101842'),'cosmetic only'),
            (raw.replace(b'GPL-3.0',b'No redistribution'),'provenance or licensing text changed'),
            (raw.replace(b'light-onlydomains.txt',b'pro-onlydomains.txt'),'provenance or licensing text changed'),
            (raw.replace(b'gitlab.com/hagezi/mirror',b'gitlab.com/other/mirror'),'provenance or licensing text changed')]:
            self.assertEqual(source_documentation(row,lambda u:raw if u=='pin' else candidate),expected)

    def test_retry_after(self):
        with patch.object(verify,'_resume',0),patch.object(verify,'_interval',1/32):
            now=verify.time.monotonic()
            verify.cooldown('45',0)
            self.assertGreaterEqual(verify._resume,now+45)
            self.assertGreater(verify._interval,1/32)
            verify.cooldown('invalid',1)
            self.assertGreaterEqual(verify._resume,now+45)

    def test_metrics(self):
        row=dict(client='Stash',format='domain',bytes=10)
        self.assertEqual(metrics.sizes(dict(files=dict(a=row,b=row,c={}))),
                         {'Stash/domain':dict(files=2,bytes=20)})

    def test_review_groups(self):
        queue=[dict(source=k,status=1,evidence=signals,fingerprint='test') for k,signals in
               [('bulk',['HaGeZi Light']),('compat',['hagezi','compat-loon-ai-non-cn','unknown']),
                ('geox',['compat-loon-ai-non-cn'])]]
        groups=upstream.review_groups(queue)
        self.assertEqual(set(groups),{'hagezi','loon-ai-geosite','compat'})
        self.assertEqual(sum(map(len,groups.values())),5)

    def test_partial_readback(self):
        checked=[]
        def flaky(p):
            checked.append(p)
            if p=='b' and checked.count('b')==1:
                raise RuntimeError('timeout') from TimeoutError()
        with patch.object(verify.time,'sleep'):
            verify.read_all(['a','b','c'],flaky,1)
        self.assertEqual(checked,['a','b','c','b'])
        def bad(p):
            raise RuntimeError('bad bytes') from ValueError('digest differs')
        with self.assertRaisesRegex(RuntimeError,'bad bytes'):
            verify.read_all(['a'],bad,1)
        def unavailable(p):
            raise RuntimeError(p) from TimeoutError()
        with patch.object(verify.time,'sleep'),self.assertRaisesRegex(RuntimeError,'unverified public paths'):
            verify.read_all(['b'],unavailable,1)

    def test_mrs_boundaries(self):
        from mrs import normalized
        self.assertNotEqual(normalized('domain',['+.example.org']),normalized('domain',['example.org']))
        ips=['192.0.2.0/25','192.0.2.128/25','2001:db8::/48']
        self.assertEqual(normalized('ipcidr',ips),normalized('ipcidr',['192.0.2.0/24',ips[-1]]))
        self.assertNotEqual(normalized('ipcidr',ips),normalized('ipcidr',ips[:2]))

    def test_schedule_boundaries(self):
        self.assertNotIn('weekday()',Path('build/monitor.py').read_text())
        workflows=Path('.github/workflows')
        verify_job=(workflows/'check.yml').read_text()
        self.assertNotIn('schedule:',verify_job)
        self.assertIn('bash tests/core.sh',verify_job)
        self.assertIn('build/health.py --full',(workflows/'audit.yml').read_text())
        self.assertIn('build/upstream.py --observe',(workflows/'upstream.yml').read_text())

if __name__=='__main__':
    unittest.main()
