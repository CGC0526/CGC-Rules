"""Exact public source output plus lossless format adapters and reuse proofs."""
import json,sys,unittest
from pathlib import Path as P
sys.path.insert(0,'.')
from build.compat import load,parse,semantic,forms,digest,raw_lines
class Compat(unittest.TestCase):
    def test_all(self):
        reg,projects,snap=load()
        m=json.loads(P('dist/manifest.json').read_text())
        self.assertEqual(len(reg),87)
        self.assertEqual(sum(v['reusePath'] is not None for v in reg.values()),5)
        self.assertEqual(len(snap),82)
        for k,r in reg.items():
            self.assertIn(r['outputPath'],m['files'])
            raw=(P('dist')/r['outputPath']).read_bytes();_,rr=parse(raw,r['ruleType'])
            self.assertEqual(semantic(rr),r['semanticSha256'],k)
            if k not in snap:continue
            self.assertEqual(raw,snap[k],k)
            self.assertEqual(digest(raw),r['sha256'],k)
            self.assertEqual((P('dist')/m['services'][k]['bulk']['matchesPath']).read_bytes(),raw)
            emitted={p:d for p,d in m['files'].items() if d.get('id')==k}
            expected={}
            for c,f,b in forms(r,raw,rr):
                path=f'{c}/{f}/{k}.'+('yaml' if f=='classical' else 'list');expected[path]=b
                if f=='classical':
                    ls=b.decode().splitlines();self.assertEqual(ls.pop(0),'payload:')
                    q='\n'.join(json.loads(x[4:]) for x in ls).encode()
                    _,rs=parse(q,'RULE-SET')
                else:_,rs=parse(b,'DOMAIN-SET' if f=='domain' else 'RULE-SET')
                self.assertEqual(rs,rr,k)
            self.assertEqual(set(expected),set(emitted))
            for path,b in expected.items():self.assertEqual((P('dist')/path).read_bytes(),b)
            self.assertFalse(m['services'][k]['bulk']['defaultEnabled'])
        self.assertEqual(set(snap)&set(json.loads(P('profiles/order.json').read_text())),set())
    def test_loon_native_scope(self):
        reg,projects,snap=load()
        native={k:r for k,r in reg.items() if r.get('nativeClient')=='Loon'}
        self.assertEqual(set(native),{'compat-loon-advertising-lite','compat-loon-ai-non-cn'})
        for k,r in native.items():
            raw=snap[k]
            _,rows=parse(raw,'RULE-SET')
            self.assertEqual(list(forms(r,raw,rows)),[('Loon','combined',raw)])
            if k.endswith('advertising-lite'):
                self.assertEqual(sum(t=='URL-REGEX' for t,v,o in rows),2)
                self.assertEqual(sum(o==('no-resolve',) for t,v,o in rows),187)
            else:
                self.assertEqual(len(rows),241)
                self.assertTrue(all(t in ('DOMAIN','DOMAIN-SUFFIX') and not o for t,v,o in rows))
    def test_primary(self):
        from build.geox_primary import verify_locked,decode,transform
        lock,projects,snap=load()
        evidence=verify_locked(lock,snap,P('dist'))
        self.assertEqual(len(evidence['geosite']['comparison']),55)
        self.assertEqual(len(evidence['geoip']['entries']),2)
        # wire-level fixture: root domain example.org tagged cn; regex omitted.
        def msg(tag,v):return bytes([tag,len(v)])+v
        domain=bytes([8,2])+msg(18,b'example.org')+msg(26,msg(10,b'cn'))
        regex=bytes([8,1])+msg(18,b'foo.*')
        site=msg(10,b'TEST')+msg(18,domain)+msg(18,regex)
        data=decode(msg(10,site),['test@cn'])
        self.assertEqual(transform(data,'test@cn'),['DOMAIN-SUFFIX,example.org'])
        self.assertEqual(transform(data,'test'),['DOMAIN-SUFFIX,example.org'])
    def test_invalid(self):
        for raw in [b'RULE-SET,https://example.com/x',b'IP-CIDR,1.2.3.4/24',b'IP-CIDR,1.2.3.4/32,REJECT',b'DOMAIN,https://example.com',b'IP-ASN,0',b'FINAL,REJECT']:
            with self.assertRaises(ValueError):parse(raw,'RULE-SET')
if __name__=='__main__':unittest.main()
