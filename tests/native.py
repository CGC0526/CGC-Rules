import sys,json,unittest
from pathlib import Path as P
sys.path.insert(0,'.')
from build.native import load,parse,KEY,RAW,LICENSE,digest,stats
class Native(unittest.TestCase):
    def test_full(self):
        r,raw,lic,lines=load()
        m=json.loads(P('dist/manifest.json').read_text())
        self.assertEqual((P('dist')/RAW).read_bytes(),raw)
        self.assertEqual((P('dist')/LICENSE).read_bytes(),lic)
        v=m['services'][KEY];self.assertEqual(v['count'],len(lines))
        self.assertEqual(v['bulk']['statistics'],stats(lines))
        self.assertFalse(v['bulk']['defaultEnabled'])
        self.assertGreater(v['bulk']['literalCoreIntersections'].get('dns-bogus-ip',0),0)
        self.assertEqual(v['bulk']['asnIntersections'],'unverified-client-database')
        files={p:d for p,d in m['files'].items() if d.get('id')==KEY}
        self.assertEqual(len(files),7)
        self.assertEqual({d['client'] for d in files.values()},{'Surge','Loon','Shadowrocket','Stash','mihomo'})
        for p,d in files.items():
            b=(P('dist')/p).read_bytes()
            self.assertEqual(digest(b),d['sha256'])
            self.assertEqual(d['license'],'AGPL-3.0')
            if p.endswith('.yaml'):
                body=b.decode().splitlines();self.assertEqual(body.pop(0),'payload:')
                decoded=[json.loads(x[4:]) for x in body]
            else:
                self.assertEqual(b,raw);decoded,_=parse(b)
            self.assertEqual(decoded,lines)
        self.assertNotIn(KEY,json.loads(P('profiles/order.json').read_text()))
        self.assertFalse(any(KEY in v for v in json.loads(P('profiles/groups.json').read_text()).values()))
    def test_invalid(self):
        _,raw,_,lines=load()
        for b in (raw.replace(lines[0].encode(),b'IP-ASN,0',1),raw.replace(lines[0].encode(),b'IP-CIDR,1.2.3.4/24',1),raw.replace(lines[0].encode(),b'IP-CIDR,1.2.3.4/32,REJECT',1)):
            with self.assertRaises(ValueError):parse(b)
if __name__=='__main__':unittest.main()
