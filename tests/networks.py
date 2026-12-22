"""Network lock and independent data/format tests."""
import json,hashlib,unittest,ipaddress,sys
from pathlib import Path
sys.path.insert(0,'.')
from build.compile import network_sources,network_rows,formats
from build.network_watch import extract,probe
class Network(unittest.TestCase):
    def test_lock(self):
        for k,r in network_sources().items():
            rows=network_rows(k,r); a=extract(Path(r['path']).read_bytes(),r['format'])
            self.assertEqual({x for _,x in rows},a if r['selection']=='all' else set(r['selection']))
            formats_by_client={}
            for client,fmt,part,text in formats(rows):
                self.assertNotIn(fmt,('non-ip','domain'))
                self.assertEqual(part,rows)
                formats_by_client.setdefault(client,set()).add(fmt)
            self.assertEqual(set(formats_by_client),{'Surge','Loon','Shadowrocket','Stash','mihomo'})
            if r.get('licensePath'):
                self.assertEqual(hashlib.sha256(Path(r['licensePath']).read_bytes()).hexdigest(),r['licenseSha256'])
            def unchanged(url):return Path(r['licensePath'] if url==r.get('licenseUrl') else r['path']).read_bytes()
            self.assertEqual(probe(k,r,unchanged),(k,'unchanged'))
            self.assertIn('retain last approved',probe(k,r,lambda _:b'10.0.0.0/8\n')[1])
    def test_scope_diff(self):
        from build.network_watch import uncovered
        a=['192.0.2.0/24','2001:db8::/32']
        b=['192.0.2.0/25','192.0.2.128/25','2001:db8::/33']
        self.assertEqual(uncovered(a,b),['2001:db8:8000::/33'])
        self.assertEqual(uncovered(b,a),[])
        self.assertEqual(uncovered(['::/126'],['::1/128']),['::/128','::2/127'])
        self.assertEqual(uncovered(['192.0.2.0/28','192.0.2.64/28'],a),[])
        self.assertEqual(uncovered(['0.0.0.0/32'],['::/128']),['0.0.0.0/32'])

    def test_publish_gate(self):
        from unittest.mock import patch
        import contextlib,io
        from build.network_watch import main
        with contextlib.redirect_stdout(io.StringIO()):
            with patch('build.network_watch.probe',side_effect=lambda k,r:(k,'unchanged')):
                self.assertEqual(main(True),0)
            with patch('build.network_watch.probe',side_effect=lambda k,r:(k,'source changed; review')):
                self.assertEqual(main(False),0)
                self.assertEqual(main(True),1)
    def test_bogus(self):
        self.assertEqual(extract(b'# test\nbogus-nxdomain=8.8.8.8\n','bogus-nxdomain'),{'8.8.8.8/32'})
        for raw in (b'bad=8.8.8.8\n',b'bogus-nxdomain=8.8.8.8/24\n',b'bogus-nxdomain=10.0.0.1\n'):
            with self.assertRaises(ValueError):extract(raw,'bogus-nxdomain')
    def test_invalid(self):
        for raw in (b'',b'10.0.0.0/8\n',b'127.0.0.1/32\n',b'8.8.8.1/24\n',b'8.8.8.8/32\n8.8.8.8/32\n'):
            with self.assertRaises(ValueError):extract(raw,'lines')
if __name__=='__main__':unittest.main()
