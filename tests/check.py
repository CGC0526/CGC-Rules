import sys,json,hashlib,re,ipaddress,unittest
from pathlib import Path as P
sys.path.insert(0,'.')
from build.compile import load,read,net,host,formats,compile_all,digest
root=P('dist')
def decode(p,b):
    lines=b.decode().splitlines()
    c,fmt,_=p.split('/')
    if p.endswith('.yaml'):
        if lines.pop(0)!='payload:' or not all(x.startswith('  - "') for x in lines): raise ValueError(p)
        lines=[json.loads(x[4:]) for x in lines]
    out=[]
    for line in lines:
        if fmt=='domain':
            prefix='.' if c=='Surge' else '+.'
            out.append(('DOMAIN-SUFFIX',host(line[len(prefix):])) if line.startswith(prefix) else ('DOMAIN',host(line)))
        elif fmt=='ipcidr':out.append(net(line))
        else:
            t,v=line.split(',')
            if t in ('DOMAIN','DOMAIN-SUFFIX'):out.append((t,host(v)))
            elif net(v)==(t,v):out.append((t,v))
            else:raise ValueError(line)
    return out
from functools import lru_cache

@lru_cache(maxsize=8192)
def parsed_network(value):
    return ipaddress.ip_network(value)

@lru_cache(maxsize=8192)
def parsed_address(h):
    try:
        return ipaddress.ip_address(h)
    except ValueError:
        return None

def hit(rows,h):
    addr=parsed_address(h)
    for t,v in rows:
        if addr is not None:
            if t.startswith('IP-') and addr in parsed_network(v):return True
        elif t=='DOMAIN' and v==h:return True
        elif t=='DOMAIN-SUFFIX' and (v==h or h.endswith('.'+v)):return True
    return False
class Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s,_,cls.rec,_=load()
        cls.m=read(root/'manifest.json')
        cls.f=cls.m['files']
        cls.groups=read('profiles/groups.json')
    def test_files(self):
        self.assertEqual(set(self.f),{str(p.relative_to(root)) for p in root.rglob('*') if p.is_file()}-{'manifest.json'})
        self.assertEqual(read(root/'provenance.json'),self.rec)
        for p,d in self.f.items():
            b=(root/p).read_bytes()
            self.assertEqual((len(b),digest(b)),(d['bytes'],d['sha256']))
            if 'client' not in d or d.get('id') in ('ads-hagezi-light','sukka-reject-ip') or d.get('id','').startswith('compat-') or self.m['services'][d['id']].get('bulk',{}).get('scope')=='regional-fallback':continue
            rows=decode(p,b)
            self.assertTrue(rows)
            self.assertEqual(len(set(rows)),len(rows))
            self.assertEqual(len(rows),d['count'])
            k=d['id']
            source=[r for n in self.groups.get(k,[k]) for r in self.s[n]]
            if d['format'] in ('domain','non-ip'):source=[r for r in source if r[0].startswith('DOMAIN')]
            if d['format'] in ('ip','ipcidr'):source=[r for r in source if r[0].startswith('IP')]
            self.assertLessEqual(set(rows),set(source))
            row_set=set(rows)
            for t,v in source:
                if t.startswith('IP'):
                    self.assertIn((t,v),row_set)
                else:
                    for h in (v,'a.'+v,'fake'+v,v+'.invalid'):
                        self.assertEqual(hit(rows,h),hit(source,h),(p,h))
    def test_regional_fallback(self):
        from build.region_fallback import CLASSES, CHECK_HOSTS, existing_domains, intersects, load
        files={p:r for p,r in self.f.items() if r.get('id') not in CLASSES}
        _,sets=load(self.s,existing_domains(files,root))
        for k,(_,_,rows) in sets.items():
            meta=self.m['services'][k]['bulk']
            self.assertEqual(meta['scope'],'regional-fallback')
            self.assertFalse(meta['defaultEnabled'])
            self.assertFalse(any(k in members for members in self.groups.values()))
            self.assertEqual(meta['variant'],'remainder' if k.endswith('-fallback') else 'standalone')
            self.assertTrue(meta['exclusiveWith'])
            self.assertIn(k,self.m['services'][meta['exclusiveWith'][0]]['bulk']['exclusiveWith'])
            if meta['variant']=='remainder':
                self.assertFalse(intersects(rows,[('DOMAIN',x) for x in CHECK_HOSTS]))
            self.assertEqual((root/meta['matchesPath']).read_text().splitlines(),[t+','+v for t,v in rows])
            for c,f,part,data in formats(rows):
                p=f'{c}/{f}/{k}.'+('yaml' if c in ('Stash','mihomo') else 'list')
                self.assertEqual(decode(p,(root/p).read_bytes()),rows)
                self.assertEqual(self.f[p]['count'],len(rows))
            for t,v in rows[::127]:
                self.assertEqual(hit(rows,'z.'+v),t=='DOMAIN-SUFFIX')
        self.assertFalse(intersects(sets['mainland-regional'][2],sets['overseas-regional'][2]))
        standalone={
            'mainland':('www.baidu.com','www.jd.com','open.douyin.com','www.alipay.com'),
            'overseas':('www.youtube.com','chatgpt.com','github.com','www.netflix.com'),
        }
        for area,probes in standalone.items():
            full=sets[area+'-regional'][2]
            other=sets[('overseas' if area=='mainland' else 'mainland')+'-regional'][2]
            for hostname in probes:
                self.assertTrue(hit(full,hostname),(area,hostname))
                self.assertFalse(hit(other,hostname),(area,hostname))
            self.assertFalse(hit(sets[area+'-fallback'][2],probes[0]))
        # Standalone coverage is not merely a remainder of this repository's other rules.
        for k in ('mainland','overseas'):
            self.assertGreater(len(sets[k+'-regional'][2]),len(sets[k+'-fallback'][2]))
    def test_short_domain_names_all_clients(self):
        manifest=read(root/'manifest.json')
        files=manifest['files']; paths=manifest['shortPaths']
        clients=set()
        for p,d in files.items():
            if not d.get('client'):continue
            self.assertFalse(P(paths.get(p,p)).stem.endswith('-domains'),p)
            stem=manifest['services'][d['id']]['shortStem']
            if d['format'] not in {'combined','non-ip','domain','classical'} or not stem.endswith('-domains'):continue
            ext=P(p).suffix
            old=str(P(p).parent/f'{stem}{ext}')
            q=f'{d["client"]}/short/{d["format"]}/{stem.removesuffix("-domains")}{ext}'
            self.assertEqual(paths[p],q)
            self.assertEqual(files[q]['aliasOf'],p)
            self.assertEqual((root/q).read_bytes(),(root/p).read_bytes())
            if old in manifest.get('retiredPaths',{}):
                self.assertNotIn(old,files)
                self.assertFalse((root/old).exists())
                self.assertEqual(manifest['retiredPaths'][old]['replacement'],q)
            else:
                self.assertEqual((root/old).read_bytes(),(root/p).read_bytes())
            clients.add(d['client'])
        self.assertEqual(clients,{'Surge','Loon','Stash','Shadowrocket','mihomo'})
    def test_priority(self):
        for client in ('Surge','Loon','Stash','Shadowrocket','mihomo'):
            sets={d['id']:decode(p,(root/p).read_bytes()) for p,d in self.f.items() if d.get('client')==client and d['format'] in ('combined','classical') and d.get('id') not in ('ads-hagezi-light','sukka-reject-ip') and not d.get('id','').startswith('compat-') and self.m['services'][d['id']].get('bulk',{}).get('scope')!='regional-fallback'}
            self.assertEqual(set(sets),set(self.s)|set(self.groups))
            for h,k in read('tests/routes.json').items():
                self.assertEqual(next((x for x in read('profiles/order.json') if hit(sets[x],h)),None),k,(client,h))
            refs=read('profiles/order.json')
            for small,v,broad,_ in read('profiles/overlaps.json'):
                if '/' in v:
                    n=ipaddress.ip_network(v)
                    for endpoint in (n.network_address,n.broadcast_address):
                        self.assertTrue(hit(sets[small],str(endpoint)) and hit(sets[broad],str(endpoint)))
                else:
                    self.assertTrue(hit(sets[small],v) and hit(sets[broad],v))
                self.assertLess(refs.index(small),refs.index(broad))
            for name in self.s:
                for t,v in sets[name]:
                    if t.startswith('IP'):continue
                    self.assertTrue(hit(sets[name],v))
                    self.assertFalse(hit(sets[name],v+'.invalid'))
                    self.assertFalse(hit(sets[name],'bad'+v))
                    self.assertEqual(hit(sets[name],'z.'+v),t=='DOMAIN-SUFFIX')
            for k in ['basic','enhanced','httpdns','ad-extended','privacy','pcdn','ads-reviewed-plus','tracking-reviewed-plus','ads-vendor-reviewed','tracking-vendor-reviewed']:
                for v in P('overrides/protect.txt').read_text().splitlines():self.assertFalse(hit(sets[k],v),(k,v))
    def test_invalid(self):
        for x in ['..','a..com','a.com.','a_b.cn','a-.cn','-abc.org','中文.cn','user@site.io','A.io','*','1.2.3.4','a'*64+'.cn','xn--.cn']:
            self.assertRaises(ValueError,host,x)
        for x in ['10.0.0.1/8','10.0.0.0/33','zz::/4','fe80::1/10']:self.assertRaises(ValueError,net,x)
        for x in ['DOMAIN-KEYWORD,google','IP-CIDR6,10.0.0.0/8','DOMAIN,test.com,REJECT','DOMAIN,*.cn']:
            self.assertRaises(ValueError,decode,'Surge/combined/test.list',x.encode())
    def test_rebuild(self):
        import tempfile,os
        import build.compile as b
        with tempfile.TemporaryDirectory() as d:
            b.out=P(d)/'dist'
            try:
                compile_all(self.m['source'])
                self.assertEqual(self.f,read(b.out/'manifest.json')['files'])
            finally:b.out=root
class V3(unittest.TestCase):
    def test_profiles(self):
        m=read(root/'manifest.json')
        self.assertEqual(m['schema'],3)
        groups=read('profiles/groups.json')
        for i,k in enumerate(read('profiles/order.json')):
            v=m['services'][k]
            a=v['profile']
            self.assertEqual(i,a['priority'])
            self.assertEqual(sum(a['types'].values()),v['count'])
            self.assertTrue(a['sources'])
            self.assertEqual(a['evidence']=='reference',a['referenceCount']>0)
            self.assertEqual(a['scope']=='exact',set(a['types'])=={'DOMAIN'})
            self.assertEqual(a['device'],'unverified')
            self.assertEqual(set(a['parents']),{g for g in groups if k in groups[g]})
            for j,_,_ in a['before']:
                self.assertLess(i,m['services'][j]['profile']['priority'])

    def test_ai_discovery(self):
        import unicodedata
        m=read(root/'manifest.json')
        index=read(root/'ai/catalog.json')
        self.assertEqual(index['releaseVersion'],m['version'])
        self.assertEqual(set(index['ids']),set(m['services']))
        self.assertEqual(index['refResolution']['stable'],'stable')
        self.assertIn('Never use manifest.source as Fixed',index['refResolution']['fixed'])
        aliases={}
        domains={t:{} for t in ('DOMAIN','DOMAIN-SUFFIX','IP-CIDR','IP-CIDR6')}
        source_rows={}
        for r in read(root/'provenance.json'):
            source_rows.setdefault(r['owner'],[]).append([r['type'],r['value']])
            domains[r['type']].setdefault(r['value'],[]).append(r['owner'])
        for table in domains.values():
            for value, owners in table.items():
                table[value]=owners[0] if len(owners)==1 else sorted(owners)
        self.assertEqual(read(root/'ai/domains.json')['matches'],domains)
        detail_cache={}
        evidence=read(root/"overrides/evidence.json")
        lock=read(root/"sources/lock.json")
        for k, v in index['ids'].items():
            official=m['services'][k]
            self.assertEqual(v['count'],official['count'])
            self.assertEqual(v['aliases'],official['aliases'])
            p=v['detail']
            if p not in detail_cache:
                x=read(root/p)
                self.assertEqual(x['releaseVersion'],m['version'])
                detail_cache[p]=x['ids']
            d=detail_cache[p][k]
            self.assertEqual(d['count'],v['count'])
            self.assertEqual(d['requiresReview'],v['requiresReview'])
            self.assertEqual(v['requiresReview'],bool(v['reviewReasons']))
            self.assertEqual(d['classification']['reviewReasons'],v['reviewReasons'])
            self.assertEqual(d['classification']['primary']['id'],v['primaryCategory'])
            self.assertIn(v['primaryCategory'],index['categories'])
            self.assertTrue(d['classification']['role'])
            self.assertEqual(d['coverageBoundary']['device'],'unverified')
            self.assertEqual(d['coverageBoundary']['business'],'unverified')
            self.assertEqual(d['device'],'unverified')
            for a in [k,*v['aliases'],v['displayName'],v['shortStem']]:
                aliases.setdefault(unicodedata.normalize('NFKC',a).casefold().strip(),set()).add(k)
            expected={}
            for p,f in m['files'].items():
                if f.get('id')==k:expected.setdefault(f['client'],{})[f['format']]=p
            self.assertEqual(d['formats'],expected)
            self.assertEqual(d['selection'],v['selection'])
            self.assertEqual(d['selection']['supported'],{c:sorted(f) for c,f in expected.items()})
            self.assertEqual(d['shortFormats'],{c:{f:m['shortPaths'].get(p,p) for f,p in fm.items()} for c,fm in expected.items()})
            for client,fmt in d['recommended'].items():
                self.assertIn(fmt,expected[client])
                if official.get('bulk',{}).get('scope')=='surge-native':
                    self.assertEqual(fmt,'domain' if client=='Surge' and official['bulk']['ruleType']=='DOMAIN-SET' else 'classical' if client in ('Stash','mihomo') else 'combined')
                elif client=='Surge':
                    self.assertEqual(fmt,'combined' if 'ip' in expected[client] else 'domain')
                elif client in ('Stash','mihomo'):self.assertEqual(fmt,'classical')
                else:self.assertEqual(fmt,'combined')
            if 'bulk' in official:
                self.assertTrue(d['requiresReview'])
                self.assertEqual(d['bulk'],official['bulk'])
                self.assertEqual(d['matchesPath'],official['bulk']['matchesPath'])
                continue
            if 'members' in official:
                self.assertEqual(d['members'],official['members'])
                self.assertEqual(d['kind'],'aggregate')
            else:
                self.assertEqual(d['matches'],source_rows[k])
                profile=official['profile']
                self.assertEqual(d['priority'],profile['priority'])
                self.assertEqual(d['groups'],profile['parents'])
                self.assertEqual(d['source'],profile['sources'])
                self.assertEqual(d['before'],sorted({x[0] for x in profile['before']}))
                self.assertEqual(d['overlapDetails'],profile['before'])
                expected_refs = {}
                for source,version in profile['sources'].items():
                    if source.startswith('@'):
                        expected_refs[source]=[u for u in evidence.get(source,[]) if u.startswith('https://')]
                    elif source=='telegram.txt':
                        expected_refs[source]=[lock['telegram']]
                    else:
                        expected_refs[source]=[f"https://github.com/{lock['project']}/blob/{version}/data/{source}"]
                self.assertEqual(d['sourceReferences'],expected_refs)
        self.assertEqual(index['aliases'],{k:sorted(v) for k,v in aliases.items()})
        self.assertTrue(index['ids']['pcdn']['requiresReview'])
        for id_ in ['auth','shared-google','aws','azure','cloudflare','banks-cn','google-family','apple-intelligence']:
            self.assertTrue(index['ids'][id_]['requiresReview'])
        self.assertEqual(index['ids']['spacex']['primaryCategory'],'aerospace')
        self.assertEqual(index['ids']['growingio']['primaryCategory'],'analytics')
        self.assertEqual(index['ids']['keep']['primaryCategory'],'fitness-wellness')
        self.assertTrue(all(v['primaryCategory'] for v in index['ids'].values()))
        self.assertTrue(index['ids']['enhanced']['requiresReview'])
        self.assertFalse(index['ids']['medical-imaging']['requiresReview'])
        self.assertEqual(sum(len(v) for v in detail_cache.values()),len(m['services']))

    def test_reference_health_and_order(self):
        from build.reference_health import references, shard, valid_url, probe, watch_document
        from build.report import relative_order
        from urllib.error import HTTPError, URLError
        from io import BytesIO
        refs=references({'@a':['https://example.com/a'],'@b':['https://example.com/a','https://example.org/x']})
        self.assertEqual(refs['https://example.com/a'],['@a','@b'])
        self.assertEqual(sum(len([u for u in refs if shard(u)==d]) for d in range(7)),len(refs))
        self.assertFalse(valid_url('https://example@example.com/'))
        self.assertFalse(valid_url('http://example.com/'))
        class Response:
            status=200
            def __enter__(self):return self
            def __exit__(self,*args):pass
        class Fake:
            def __init__(self, sequence):self.sequence=iter(sequence);self.methods=[]
            def open(self, req, timeout):
                self.methods.append(req.get_method())
                code=next(self.sequence)
                if code==200:return Response()
                if code==0:raise URLError('timeout')
                raise HTTPError(req.full_url,code,'error',{},BytesIO())
        class DocResponse(Response):
            def read(self,n):return b'<html>api.example.com</html>'
        class DocOpener:
            def open(self,req,timeout):return DocResponse()
        self.assertEqual(watch_document({'url':'https://example.com','anchors':['api.example.com','new.example.com']},DocOpener()),('anchors-missing-review',['new.example.com']))
        fake=Fake([405,200])
        self.assertEqual(probe('https://example.com/a',fake),('reachable',200))
        self.assertEqual(fake.methods,['HEAD','GET'])
        for code,result in [(301,'redirect-review'),(404,'missing-review'),(429,'blocked-or-limited'),(503,'temporary-error'),(0,'unreachable')]:
            self.assertEqual(probe('https://example.com/a',Fake([code]))[0],result)
        def orders(*ids):return {k:{'profile':{'priority':i}} for i,k in enumerate(ids)}
        a=relative_order(orders('a','b','c'),orders('new','a','b','c'))
        self.assertEqual(a['rankShiftCount'],3);self.assertEqual(a['relativeOrderChanged'],[])
        b=relative_order(orders('a','b','c'),orders('b','a','c'))
        self.assertEqual(b['relativeInversionCount'],1)
        self.assertEqual(b['relativeOrderChanged'],['a','b'])

    def test_reduction(self):
        from build.compile import reduce_group
        cases=[('DOMAIN','badexample.org'),('DOMAIN','a.example.org'),('DOMAIN-SUFFIX','example.org'),
               ('IP-CIDR','10.0.0.0/9'),('IP-CIDR','10.0.0.0/8'),
               ('IP-CIDR6','2001:db8::/48'),('IP-CIDR6','2001:db8::/32')]
        self.assertEqual(list(reduce_group(cases)),[cases[i] for i in (0,2,4,6)])

class CoverageTests(unittest.TestCase):
    def test_boundaries(self):
        from build.coverage_map import compare
        d, s = 'DOMAIN', 'DOMAIN-SUFFIX'
        rows = {(d,'badexample.org'), (s,'example.org'), (d,'example.org'), (d,'a.example.org')}
        narrow = ('login', {(d,'a.example.org')})
        broad = ('base', {(s,'example.org')})
        def check(order):
            return {row:(status, full, part) for row,status,full,part in compare(rows,order)}
        result = check([narrow])
        self.assertEqual(result[s,'example.org'][0], 'partial')
        self.assertEqual(result[d,'example.org'][0], 'absent')
        result = check([narrow,broad])
        self.assertEqual(result[d,'badexample.org'][0], 'absent')
        self.assertEqual(result[d,'a.example.org'][1][1], 'login')
        self.assertEqual(result[s,'example.org'][2][1], 'login')
        self.assertIsNone(check([broad,narrow])[s,'example.org'][2])
        self.assertEqual(check([('root',{(d,'example.org')})])[s,'example.org'][0], 'partial')

    def test_client_consistency(self):
        import subprocess
        result = json.loads(subprocess.check_output([sys.executable, 'build/service_review.py']))
        self.assertEqual(len(result['services']), 300)
        self.assertEqual(result['verifiedFiles'], 5*result['verifiedSets'])
        from build.coverage_map import CLIENTS, report, decode_combined
        for client in CLIENTS:
            summary = report(root, 'mainland-plus', ['mainland-regional'], client=client)
            self.assertEqual(summary['targetRows'], sum(summary[key] for key in ('covered','partial','absent')))
            self.assertRaises(ValueError, report, root, 'telegram', ['../unknown'], client=client)
        for bad in (b'payload: []', b'payload:\n  - "DOMAIN,sample.org,option"', b'payload:\n  - DOMAIN,x'):
            with self.assertRaises(ValueError):
                list(decode_combined(bad, True))

    def test_portal_boundaries(self):
        m = read(root/'manifest.json')
        catalog = read(root/'ai/catalog.json')['ids']
        evidence = read('overrides/evidence.json')
        for group in ('uni-portals','med-portals','markets-portals','public-portals'):
            for k in [group]+m['services'][group]['members']:
                self.assertEqual(catalog[k]['reviewReasons'], ['website-entry-only'])
                if k == group:
                    continue
                path = 'Loon/combined/'+k+'.list'
                rows = decode(path,(root/path).read_bytes())
                self.assertTrue(rows)
                for kind, name in rows:
                    self.assertEqual(kind, 'DOMAIN')
                    self.assertIn('https://'+name+'/', evidence[m['services'][k]['source']])
                    self.assertFalse(hit(rows,'sub.'+name))
                    self.assertFalse(hit(rows,name+'.invalid'))

    def test_regional_delta(self):
        from build.coverage_map import report
        manifest = read(root/'manifest.json')
        ids = sorted(k for k,d in manifest['services'].items() if 'profile' in d)
        ids += sorted(d['id'] for d in manifest['files'].values()
                      if d.get('client')=='Loon' and d.get('format')=='combined'
                      and d['id'].startswith('compat-'))
        baseline = {
            'mainland-plus':'233b8a47bdbadcb32a57a4dd0d44995b7de62dae3d15b00430e156530c2eba79',
            'mainland-regional':'fb38f1ba0160cd546545125fd115195f6517519eb558eecc30a46a00747a8a3d',
            'global-plus':'87bc0debe6a5eb1fa617cd10f36c29635aff0f527ec6c759ecd349f14187e90e',
            'overseas-regional':'610bfc538ad2ebe8dae456b033757380989e2c4913f4ef9d5359f4d0009cb1b9',
        }
        for side, old in [('mainland','mainland-plus'),('overseas','global-plus')]:
            regional = side+'-regional'
            for target, selected in [(old,[regional]),(regional,ids+[side+'-fallback'])]:
                with self.subTest(target=target):
                    result = report(root,target,selected,True)
                    delta = [(row,status) for row,status,*_ in result['rows'] if status!='covered']
                    actual = digest(json.dumps(delta).encode())
                    self.assertEqual(actual, baseline[target],
                                     f"Review {target} migration before updating baseline: {delta[:3]}")

class IndependentContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog=read(root/'ai/catalog.json')
        cls.manifest=read(root/'manifest.json')

    def test_selection(self):
        from build.selection import lookup, validate_order
        from build.coverage_map import CLIENTS
        ids=self.catalog['ids']
        for key,item in ids.items():
            s=item['selection']
            self.assertTrue(s['purpose'] and s['supported'])
            self.assertEqual(s['standalone'],not s['optionalDerivative'])
            self.assertEqual(s['optionalDerivative'],key in ('mainland-fallback','overseas-fallback'))
            for client,f in s['recommended'].items():
                self.assertIn(f,s['supported'][client])
        for alias,expected in self.catalog['aliases'].items():
            if len(expected)>1:
                r=lookup(self.catalog,alias)
                self.assertTrue(r['ambiguous'])
                self.assertEqual([v['id'] for v in r['candidates']],expected)
        self.assertTrue(lookup(self.catalog,'AI · SukkaLab 兼容原版')['ambiguous'])
        for client in CLIENTS:
            for side in ('mainland','overseas'):
                sequence=[side+'-regional',side+'-fallback']
                for pair in (sequence,sequence[::-1]):
                    self.assertRaises(ValueError,validate_order,self.catalog,pair,client)
            for region in ('overseas-regional','overseas-fallback'):
                validate_order(self.catalog,['apple-cn-cdn',region],client)
                self.assertRaisesRegex(ValueError,'precede',validate_order,self.catalog,[region,'apple-cn-cdn'],client)

    def isolated(self,key,client):
        ref=self.catalog['ids'][key]
        detail=read(root/ref['detail'])['ids'][key]
        spec=ref['selection']
        self.assertTrue(spec['standalone'])
        fmt=spec['recommended'][client]
        path=detail['formats'][client][fmt]
        return decode(path,(root/path).read_bytes())

    def test_single_subscription(self):
        for key,(positive,negative) in read('tests/standalone.json').items():
            for client in self.catalog['ids'][key]['selection']['supported']:
                rows=self.isolated(key,client)
                for h in positive+negative:
                    self.assertEqual(hit(rows,h),h in positive,(client,key,h))
        for client in self.catalog['ids']['apple-cn-cdn']['selection']['supported']:
            h='a1.mzstatic.com'
            keys=['apple-cn-cdn','overseas-regional']
            matching=[k for k in keys if hit(self.isolated(k,client),h)]
            self.assertEqual(matching,keys)
            self.assertEqual(matching[0],'apple-cn-cdn')

    def test_vercel_overlap_review(self):
        from build.region_fallback import reviewed_pairs,review_overlap
        from build.selection import validate_order
        from build.coverage_map import CLIENTS
        key='overseas-fallback'
        registry=read('overrides/regional-overlaps.json')
        self.assertEqual(registry,self.manifest['services'][key]['bulk']['reviewedOverlaps'])
        owner='compat-geox-vercel-rules'
        pairs=[(owner,'DOMAIN-SUFFIX',name) for name in ('v0.com','turborepo.dev')]
        self.assertEqual(reviewed_pairs(pairs,registry),set())
        with self.assertRaisesRegex(ValueError,'stale'):
            reviewed_pairs(pairs[:1],registry)
        for extra in [('other','DOMAIN-SUFFIX','v0.com'),(owner,'DOMAIN','api.v0.com')]:
            with self.assertRaisesRegex(ValueError,'manual review'):
                review_overlap(key,[('DOMAIN-SUFFIX','v0.com')],reviewed_pairs(pairs+[extra],registry))
        for client in CLIENTS:
            validate_order(self.catalog,[owner,key],client)
            with self.assertRaisesRegex(ValueError,'precede'):
                validate_order(self.catalog,[key,owner],client)
            for k in (owner,key,'overseas-regional'):
                item=self.catalog['ids'][k]
                d=read(root/item['detail'])['ids'][k]
                path=d['formats'][client][d['recommended'][client]]
                rows=decode(path,(root/path).read_bytes())
                for _,_,v in pairs:
                    self.assertTrue(hit(rows,'probe.'+v))
                    self.assertFalse(hit(rows,v+'.invalid'))

    def test_supplement_review(self):
        from build.region_fallback import review_overlap
        for side in ('mainland','overseas'):
            for a,b in [('DOMAIN','DOMAIN-SUFFIX'),('DOMAIN-SUFFIX','DOMAIN')]:
                narrow=('DOMAIN','a1.mzstatic.com')
                broad=('DOMAIN-SUFFIX','mzstatic.com')
                with self.assertRaisesRegex(ValueError,'manual review'):
                    review_overlap(side+'-fallback',[narrow if a=='DOMAIN' else broad],
                                   {narrow if b=='DOMAIN' else broad})

    def test_scope_separation(self):
        from build.scope_report import Scope,both,assess
        a=Scope([('DOMAIN-SUFFIX','example.org'),('IP-CIDR','192.0.2.0/24'),('IP-CIDR6','2001:db8::/32')])
        b=Scope([('DOMAIN','login.example.org'),('IP-CIDR','192.0.2.0/25'),
                 ('IP-CIDR','192.0.2.128/25'),('IP-CIDR6','2001:db8::/48')])
        comparison=both(a,b)
        forward=comparison['referenceInCandidate']
        self.assertEqual(forward['domain']['partial'],1)
        self.assertEqual(forward['ipv4']['covered'],1)
        self.assertEqual(forward['ipv6']['partial'],1)
        self.assertEqual(comparison['candidateInReference']['domain']['covered'],1)
        r=assess(root,'youtube','Loon',[('DOMAIN','www.youtube.com'),('DOMAIN','account.apple.com')])
        self.assertEqual(r['standalone']['referenceInCandidate']['domain']['covered'],1)
        self.assertEqual(r['repository']['referenceInCandidate']['domain']['covered'],2)
        self.assertIsNone(r['device']['hits'])

    def test_shared_selectors(self):
        from build.compile import reduce_group
        from unittest.mock import patch
        original=P.read_text
        def fixture(path,*a,**kw):
            s=original(path,*a,**kw)
            if str(path)=='rules/services.tsv':
                s+='probe Duplicate @apple push.apple.com =account.apple.com\n'
            if str(path)=='profiles/order.json':
                s=json.dumps(json.loads(s)+['probe'])
            return s
        with patch.object(P,'read_text',fixture):
            services,_,_,overlaps=load()
        for k in ('apns','auth'):
            common=set(services['probe']) & set(services[k])
            self.assertEqual(len(common),1)
            _,name=next(iter(common))
            self.assertIn([k,name,'probe',name],overlaps)
        union=services['probe']+services['apns']+services['auth']
        self.assertEqual(len(list(reduce_group(union))),len(set(union)))

if __name__=='__main__':unittest.main(verbosity=2)
