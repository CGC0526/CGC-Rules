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
            if d.get('id')=='cn-business-direct':
                from build.policy_overlay import HOSTS
                self.assertEqual(rows,[('DOMAIN',h) for h in HOSTS])
                self.assertEqual(d['count'],4)
                continue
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
        from build.region_fallback import CLASSES, intersects, load
        _,sets=load(self.s)
        from build.region_supplements import REGISTRY,read_registry
        raw,entries=read_registry()
        self.assertTrue(entries,'dev exact regional registry missing')
        self.assertEqual((root/REGISTRY).read_text(),raw)
        self.assertEqual(self.f[str(REGISTRY)]['sha256'],digest(raw.encode()))
        for entry in entries:
            self.assertIn(('DOMAIN',entry['host']),sets[entry['region']][2])
        self.assertEqual(set(CLASSES),{'mainland-regional','overseas-regional'})
        self.assertTrue({'mainland-fallback','overseas-fallback'}.isdisjoint(self.m['services']))
        for k,(_,_,rows) in sets.items():
            meta=self.m['services'][k]['bulk']
            self.assertEqual(meta['scope'],'regional-fallback')
            self.assertFalse(meta['defaultEnabled'])
            self.assertFalse(any(k in members for members in self.groups.values()))
            self.assertEqual(meta['variant'],'standalone')
            self.assertFalse(meta.get('exclusiveWith'))
            self.assertEqual(self.m['services'][k]['displayName'],
                             {'mainland-regional':'大陆兜底规则','overseas-regional':'海外兜底规则'}[k])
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
            sets={d['id']:decode(p,(root/p).read_bytes()) for p,d in self.f.items() if d.get('client')==client and d['format'] in ('combined','classical') and d.get('id') not in ('ads-hagezi-light','sukka-reject-ip','cn-business-direct') and not d.get('id','').startswith('compat-') and self.m['services'][d['id']].get('bulk',{}).get('scope')!='regional-fallback'}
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
            self.assertEqual(official['recommended'],d['recommended'])
            self.assertEqual(d['selection']['supported'],{c:sorted(f) for c,f in expected.items()})
            self.assertEqual(d['shortFormats'],{c:{f:m['shortPaths'].get(p,p) for f,p in fm.items()} for c,fm in expected.items()})
            for client,fmt in d['recommended'].items():
                self.assertIn(fmt,expected[client])
                if official.get('bulk',{}).get('scope')=='surge-native':
                    self.assertEqual(fmt,'domain' if client=='Surge' and official['bulk']['ruleType']=='DOMAIN-SET' else 'classical' if client in ('Stash','mihomo') else 'combined')
                elif client=='Surge':
                    self.assertEqual(fmt,'combined' if 'ip' in expected[client] else 'domain')
                elif client in ('Stash','mihomo'):
                    choices=expected[client]
                    preferred='classical'
                    if official.get('bulk',{}).get('scope')!='native-ip-asn':
                        for form in ('domain','ipcidr'):
                            if form in choices and m['files'][choices[form]]['count']==official['count']:
                                preferred=form
                                break
                    self.assertEqual(fmt,preferred,(client,k))
                    if preferred!='classical':
                        def parsed(f):
                            path=choices[f]
                            return decode(path,(root/path).read_bytes())
                        self.assertEqual(parsed(preferred),parsed('classical'),(client,k))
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
        endpoints = read('tests/portal-endpoints.json')
        verified = {}
        for group in ('uni-portals','med-portals','markets-portals','public-portals'):
            for k in [group]+m['services'][group]['members']:
                reason = 'documented-endpoints' if k in endpoints else 'website-entry-only'
                if k == group:
                    expected={'documented-endpoints' if x in endpoints else 'website-entry-only' for x in m['services'][group]['members']}
                    self.assertEqual(set(catalog[k]['reviewReasons']),expected)
                else:
                    self.assertEqual(catalog[k]['reviewReasons'],[reason])
                    self.assertEqual(catalog[k]['selection']['documentedEndpoints'],len(endpoints.get(k,{})))
                if k == group:
                    continue
                path = 'Loon/combined/'+k+'.list'
                rows = decode(path,(root/path).read_bytes())
                self.assertTrue(rows)
                source_evidence = evidence[m['services'][k]['source']]
                registered = endpoints.get(k, {})
                homepage_count = 0
                for kind, name in rows:
                    self.assertEqual(kind, 'DOMAIN')
                    if name in registered:
                        proof = registered[name]
                        self.assertTrue(proof.startswith('https://'))
                        self.assertIn(proof, source_evidence)
                        verified.setdefault(k, {})[name] = proof
                    else:
                        self.assertIn('https://'+name+'/', source_evidence)
                        homepage_count += 1
                    self.assertFalse(hit(rows,'sub.'+name))
                    self.assertFalse(hit(rows,name+'.invalid'))
                self.assertEqual(homepage_count, 1)
        self.assertEqual(verified, endpoints)

    def test_regional_delta(self):
        from build.coverage_map import report
        # Keep the previously reviewed migration floor; intended coverage expansion
        # can reduce the gap, but must not silently create new uncovered traffic.
        for region, curated, maximum_absent in [('mainland-regional','mainland-plus',4),
                                                ('overseas-regional','global-plus',118)]:
            with self.subTest(region=region):
                result=report(root,curated,[region],True)
                self.assertLessEqual(result['absent'],maximum_absent)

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
            self.assertTrue(s['standalone'])
            self.assertFalse(s['optionalDerivative'])
            for client,f in s['recommended'].items():
                self.assertIn(f,s['supported'][client])
        for alias,expected in self.catalog['aliases'].items():
            if len(expected)>1:
                r=lookup(self.catalog,alias)
                self.assertTrue(r['ambiguous'])
                self.assertEqual([v['id'] for v in r['candidates']],expected)
        self.assertTrue(lookup(self.catalog,'AI · SukkaLab 兼容原版')['ambiguous'])
        for client in CLIENTS:
            validate_order(self.catalog,['mainland-regional','overseas-regional'],client)
            validate_order(self.catalog,['apple-cn-cdn','overseas-regional'],client)
            self.assertRaisesRegex(ValueError,'precede',validate_order,self.catalog,
                                   ['overseas-regional','apple-cn-cdn'],client)

    def isolated(self,key,client):
        ref=self.catalog['ids'][key]
        detail=read(root/ref['detail'])['ids'][key]
        spec=ref['selection']
        self.assertTrue(spec['standalone'])
        fmt=spec['recommended'][client]
        path=detail['formats'][client][fmt]
        return decode(path,(root/path).read_bytes())

    def test_subscription_contracts(self):
        from fnmatch import fnmatchcase
        files=self.manifest['files']
        for key,hosts in {
            'adobe':['ad.adobe-identity.com','api-cna01.adobe-services.com','ccext.adobecces.com',
                     'slp-statics.astockcdn.net','www-prod.adobesunbreak.com'],
            'docker':['dhi.io']}.items():
            compat='compat-geox-'+key+'-rules'
            originals=[p for p,v in files.items() if v.get('id')==compat]
            self.assertEqual({files[p]['client'] for p in originals},
                             {'Surge','Loon','Shadowrocket','Stash','mihomo'})
            for p in originals:
                client=files[p]['client']
                core=self.isolated(key,client)
                upstream=decode(p,(root/p).read_bytes())
                if client in ('Surge','Loon'):
                    alias=client+'/short/combined/'+key+'.list'
                    self.assertEqual(files[alias]['aliasOf'],p)
                    self.assertEqual((root/p).read_bytes(),(root/alias).read_bytes())
                for h in hosts:
                    self.assertIn(('DOMAIN',h),core)
                    self.assertFalse(hit(core,h+'.invalid'))
                    self.assertFalse(hit(upstream,h),(p,h,'reassess distinct compatibility ID'))
        alias='Surge/combined/ad-reject.list'
        original=files[alias]['aliasOf']
        self.assertEqual(files[original]['id'],'compat-sukka-reject-rules')
        self.assertEqual((root/alias).read_bytes(),(root/original).read_bytes())
        self.assertNotIn('Loon/combined/ad-reject.list',files)
        golden=set(P('overrides/protect.txt').read_text().splitlines())
        golden.update(read('tests/routes.json').keys())
        for positives,_ in read('tests/standalone.json').values():
            golden.update(positives)
        golden.add('weatherkit.apple.com')
        matches=set()
        keywords=[]
        for line in (root/original).read_text().splitlines():
            if not line.startswith('DOMAIN'):continue
            kind,value=line.split(',',1)
            self.assertIn(kind,('DOMAIN','DOMAIN-SUFFIX','DOMAIN-WILDCARD','DOMAIN-KEYWORD'))
            if kind=='DOMAIN-KEYWORD':keywords.append(value)
            for h in golden:
                if parsed_address(h) is not None:continue
                yes=(value in h if kind=='DOMAIN-KEYWORD' else fnmatchcase(h,value)
                     if kind=='DOMAIN-WILDCARD' else hit([(kind,value)],h))
                if yes:matches.add((h,line))
        print('Surge static keywords',len(keywords),'short <=5',sorted(k for k in keywords if len(k)<=5),
              'golden',len(golden),'hits',sorted(matches))
        self.assertIn('adspace',keywords)
        self.assertIn('adspace',[k for k in keywords if k in 'deadspacegame.com'])
        # Fixed v5.0.3 intersections remain visible. No general owner exemption.
        prior={
            ('admob.xiaomi.com','DOMAIN-KEYWORD,admob'):'ads-xiaomi-endpoints',
            ('incoming.telemetry.mozilla.org','DOMAIN-SUFFIX,telemetry.mozilla.org'):'tracking-mozilla-endpoints',
            ('incoming-telemetry.thunderbird.net','DOMAIN-SUFFIX,incoming-telemetry.thunderbird.net'):'tracking-mozilla-endpoints',
            ('httpdns.bilivideo.com','DOMAIN,httpdns.bilivideo.com'):'httpdns'}
        routes=read('tests/routes.json')
        protected=set(P('overrides/protect.txt').read_text().splitlines())
        self.assertFalse({h for h,_ in matches} & protected)
        for pair in matches:
            self.assertIn(pair,prior,'new static intersection requires independent review')
            self.assertEqual(routes[pair[0]],prior[pair])
        print('STATIC REVIEW ONLY: adspace / deadspacegame.com; HTTPDNS functional impact unresolved')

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

    def test_bilibili_independent_av_scope(self):
        from build.coverage_map import CLIENTS
        from build.selection import validate_order
        # Explicitly reviewed union from the unchanged V2Fly snapshots and
        # existing reviewed CDN provider, not a recursive include of games.
        core = {'bilibili.com','b23.tv','biliapi.com','biliapi.net','acg.tv',
                'acgvideo.com','bili22.cn','bili23.cn','bili33.cn','bili2233.cn',
                'bilibili.tv','biliintl.com'}
        locked = {line.split()[0] for line in P('sources/data/bilibili').read_text().splitlines()
                  if line.strip() and not line.startswith('#')}
        self.assertTrue(core <= locked)
        game = {line.strip() for line in P('sources/data/bilibili-game').read_text().splitlines()
                if line.strip() and not line.startswith('#')}
        for client in CLIENTS:
            av, cdn, risk, dns, media = (self.isolated(k,client) for k in
                ('bilibili','bilibili-cdn','pcdn','httpdns','media-cn-expanded'))
            self.assertEqual(set(av),set(cdn)|{('DOMAIN-SUFFIX',v) for v in core})
            self.assertEqual(len(av),21)
            self.assertEqual(len(cdn),9)
            self.assertTrue(set(cdn) <= set(av))
            for domain in game | {'bilibilipay.cn','bilibilipay.com','maoer.com',
                                  'missevan.com','bilicomic.com','bilicomics.com'}:
                self.assertFalse(hit(av,domain),(client,domain))
            # Model actual group intent: existing security specialists remain
            # ahead, then the complete Bilibili provider, then media fallback.
            for host, key in [('pcdn.biliapi.net','pcdn'),
                              ('httpdns.bilivideo.com','httpdns'),
                              ('api.biliapi.net','bilibili'),
                              ('live-comet.mcdn.bilivideo.cn','bilibili'),
                              ('www.bilibili.tv','bilibili'),
                              ('www.iqiyi.com','media-cn-expanded')]:
                chain = zip(('pcdn','httpdns','bilibili','media-cn-expanded'),
                            (risk,dns,av,media))
                self.assertEqual(next((k for k,r in chain if hit(r,host)),None),key,(client,host))
            validate_order(self.catalog,['pcdn','httpdns','bilibili','bilibili-cdn','mainland-regional'],client)
            self.assertRaisesRegex(ValueError,'precede',validate_order,self.catalog,
                                   ['bilibili-cdn','bilibili'],client)

    def test_news_overseas_shopping_scope(self):
        from build.coverage_map import CLIENTS
        from build.selection import validate_order
        news = self.manifest['services']['news']
        shopping = self.manifest['services']['shopping-overseas']
        self.assertTrue({'bloomberg','reuters','wsj','ft','economist','nytimes',
                         'washington-post','bbc','cnn','cnbc','ap','theguardian',
                         'nikkei','scmp'} <= set(news['members']))
        self.assertTrue({'amazon-retail-overseas','ebay','bestbuy-retail-overseas',
                         'target','costco','walmart-retail-overseas','iherb',
                         'newegg','bh-photo-video','rakuten-retail-overseas',
                         'mercari','farfetch-retail-overseas','ssense','stockx',
                         'sephora'} <= set(shopping['members']))
        self.assertTrue({'taobao','jd','pinduoduo','amazon','rakuten'} <=
                        set(self.manifest['services']['shopping']['members']))
        self.assertTrue({'bbc','economist','nikkei','bloomberg'} <=
                        set(self.manifest['services']['news-intl']['members']))
        # Run each provider independently on every recommended native format,
        # then use a reference client order to prove overlapping rules need not
        # be deleted from the original aggregations.
        for client in CLIENTS:
            for selected,broad,positive,outside in (
                    ('news','news-intl','www.economist.com','news.google.com'),
                    ('shopping-overseas','shopping','www.ebay.com','www.jd.com')):
                narrow_rows,broad_rows=(self.isolated(k,client) for k in (selected,broad))
                self.assertTrue(hit(narrow_rows,positive))
                self.assertTrue(hit(broad_rows,positive))
                self.assertFalse(hit(narrow_rows,outside))
                validate_order(self.catalog,[selected,broad,'overseas-regional'],client)
                self.assertRaisesRegex(ValueError,'precede',validate_order,self.catalog,
                                       ['overseas-regional',selected],client)
            for key,host in [('apple-news','news.apple.com'),('google-news','news.google.com'),
                             ('payment','checkout.paypal.com'),('aws','unrelated.s3.amazonaws.com')]:
                self.assertTrue(hit(self.isolated(key,client),host))
                self.assertFalse(hit(self.isolated('news',client),host))
                self.assertFalse(hit(self.isolated('shopping-overseas',client),host))

    def test_e18_exact_policy_overlay(self):
        from build.policy_overlay import HOSTS,KEY,PARENT
        from build.selection import validate_order
        for client in self.catalog['ids'][KEY]['selection']['supported']:
            overlay=self.isolated(KEY,client)
            self.assertEqual(overlay,[('DOMAIN',h) for h in HOSTS])
            validate_order(self.catalog,[KEY,PARENT,'mainland-regional'],client)
            self.assertRaisesRegex(ValueError,'precede',validate_order,self.catalog,[PARENT,KEY],client)
            for h in HOSTS:
                self.assertTrue(hit(self.isolated(PARENT,client),h))
                self.assertTrue(hit(self.isolated('mainland-regional',client),h))
                self.assertFalse(hit(overlay,'sub.'+h))
                self.assertFalse(hit(overlay,h+'.invalid'))
        self.assertEqual(self.manifest['services'][KEY]['bulk']['policy'],'DIRECT')
    def test_rc_translate_exact_intent(self):
        from build.selection import validate_order
        key='translate'
        hosts=['translate.googleapis.com','translate.google.com']
        intent=self.manifest['services'][key]['policyIntent']
        self.assertEqual(intent['policy'],'DIRECT')
        self.assertFalse(intent['automatic'])
        self.assertFalse(intent['mitmChanges'])
        for client in self.catalog['ids'][key]['selection']['supported']:
            contract=self.catalog['ids'][key]['selection']
            self.assertEqual(contract['policyIntent'],intent)
            self.assertEqual(self.isolated(key,client),[('DOMAIN',h) for h in hosts])
            for target in intent['before']:
                validate_order(self.catalog,[key,target],client)
                self.assertRaisesRegex(ValueError,'precede',validate_order,self.catalog,[target,key],client)
            for h in hosts:
                self.assertTrue(hit(self.isolated(key,client),h))
                for probe in ('sub.'+h,'fake'+h,h+'.invalid'):
                    self.assertFalse(hit(self.isolated(key,client),probe))
            for h in ('google.com','googleapis.com','www.google.com','play.googleapis.com','gmail.com'):
                self.assertFalse(hit(self.isolated(key,client),h))
    def test_download_specialists_precede_regional(self):
        from build.coverage_map import CLIENTS
        from build.selection import validate_order
        region = 'overseas-regional'
        cases = [
            ('download-cn-selected', 'dl.delivery.mp.microsoft.com'),
            ('download-vendor-selected', 'download.epicgames.com'),
            ('apple-update', 'swcdn.apple.com'),
            ('apple-update', 'gdmf.apple.com'),
            ('apple-update', 'gdmf-ados.apple.com'),
        ]
        for client in CLIENTS:
            fallback = self.isolated(region, client)
            for specialist, host in cases:
                with self.subTest(client=client, specialist=specialist, host=host):
                    order = [specialist, region]
                    validate_order(self.catalog, order, client)
                    self.assertRaisesRegex(ValueError, 'precede', validate_order,
                                           self.catalog, order[::-1], client)
                    primary = self.isolated(specialist, client)
                    self.assertTrue(hit(primary, host))
                    self.assertTrue(hit(fallback, host))
                    self.assertFalse(hit(primary, host + '.invalid'))
                    self.assertFalse(hit(fallback, host + '.invalid'))
                    self.assertEqual(next(k for k, rr in [(specialist, primary), (region, fallback)]
                                          if hit(rr, host)), specialist)

    def test_portal_standalone(self):
        from build.coverage_map import CLIENTS
        for k,endpoints in read('tests/portal-endpoints.json').items():
            source=self.manifest['services'][k]
            self.assertEqual(source['portalProof']['endpoints'],endpoints)
            for client in CLIENTS:
                rows=self.isolated(k,client)
                for h in [source['portalProof']['homepage'],*endpoints]:
                    with self.subTest(client=client,portal=k,host=h):
                        self.assertTrue(hit(rows,h))
                        for bad in ('sub.'+h,h+'.invalid','example.org'):
                            self.assertFalse(hit(rows,bad))

    def test_supplement_proof(self):
        from build.compile import supplement
        name='api.example.org'
        url='https://example.org/api'
        proof={'host':name,'purpose':'API','proof':url,'ownership':'dedicated','reviewed':'2026-12-21'}
        evidence={'@exact-demo-'+name:[url]}
        cases={'demo':[[name],['sub.'+name,name+'.invalid']]}
        self.assertEqual(supplement('demo',proof,evidence,cases)[0],name)
        for delta in ({'ownership':'shared'},{'host':'*.example.org'},{'proof':'https://example.com/'},{'purpose':''}):
            with self.assertRaises(ValueError):
                supplement('demo',{**proof,**delta},evidence,cases)
        for refs,tests in (({},cases),(evidence,{})):
            with self.assertRaises(ValueError):
                supplement('demo',proof,refs,tests)

    def test_update_vs_download(self):
        from build.coverage_map import CLIENTS
        from build.selection import validate_order
        for client in CLIENTS:
            for pack in ('download-cn-selected','download-vendor-selected'):
                order=['apple-update',pack,'overseas-regional']
                validate_order(self.catalog,order,client)
                with self.assertRaisesRegex(ValueError,'precede'):
                    validate_order(self.catalog,[pack,'apple-update'],client)
                for key in order:
                    rows=self.isolated(key,client)
                    self.assertTrue(hit(rows,'swcdn.apple.com'))
                    self.assertFalse(hit(rows,'swcdn.apple.com.invalid'))

    def test_update_not_lost_to_general_apple(self):
        from build.coverage_map import CLIENTS
        for client in CLIENTS:
            update=self.isolated('apple-update',client)
            generic=self.isolated('apple',client)
            for hostname in ('mesu.apple.com','gdmf.apple.com','gdmf-ados.apple.com'):
                self.assertTrue(hit(update,hostname))
                self.assertTrue(hit(generic,hostname))
                priority=[('apple-update',update),('apple',generic)]
                self.assertEqual(next(k for k,rows in priority if hit(rows,hostname)),'apple-update')
                self.assertEqual(next(k for k,rows in reversed(priority) if hit(rows,hostname)),'apple')
            self.assertFalse(hit(update,'account.apple.com'))

    def test_vercel_priority_with_region(self):
        from build.selection import validate_order
        from build.coverage_map import CLIENTS
        key='overseas-regional'
        owner='compat-geox-vercel-rules'
        for client in CLIENTS:
            validate_order(self.catalog,[owner,key],client)
            with self.assertRaisesRegex(ValueError,'precede'):
                validate_order(self.catalog,[key,owner],client)
            for k in (owner,key):
                rows=self.isolated(k,client)
                for v in ('v0.com','turborepo.dev'):
                    self.assertTrue(hit(rows,'probe.'+v))
                    self.assertFalse(hit(rows,v+'.invalid'))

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
