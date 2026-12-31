"""All exact filter entries, source and client outputs are verified independently."""
import sys,json,unittest
from pathlib import Path as P
sys.path.insert(0,'.')
from build.bulk import load,parse,KEY,RAW,GPL
from build.compile import read,digest
from check import decode
class Bulk(unittest.TestCase):
    def test_every_client(self):
        r,raw,license,hosts=load()
        m=read('dist/manifest.json');v=m['services'][KEY]
        self.assertEqual((P('dist')/RAW).read_bytes(),raw)
        self.assertEqual((P('dist')/GPL).read_bytes(),license)
        self.assertEqual(v['count'],len(hosts))
        self.assertFalse(v['bulk']['defaultEnabled'])
        self.assertTrue(v['bulk']['requiresReview'])
        expected=[('DOMAIN',x) for x in hosts]
        files={p:d for p,d in m['files'].items() if d.get('id')==KEY}
        self.assertEqual(len(files),9)
        self.assertEqual({d['client'] for d in files.values()},{'Surge','Loon','Shadowrocket','Stash','mihomo'})
        for p,d in files.items():
            b=(P('dist')/p).read_bytes()
            self.assertEqual(d['sha256'],digest(b))
            self.assertEqual(d['license'],'GPL-3.0')
            self.assertEqual(decode(p,b),expected)
        self.assertNotIn(KEY,read('profiles/order.json'))
        self.assertFalse(any(KEY in v for v in read('profiles/groups.json').values()))
        self.assertFalse(any(r['owner']==KEY for r in read('dist/provenance.json')))
        c=read('dist/ai/catalog.json')
        self.assertEqual(c['refResolution']['bulkMatches'][KEY],RAW)
        self.assertTrue(c['ids'][KEY]['requiresReview'])
    def test_fail_closed(self):
        _,raw,_,_=load()
        for changed in (raw.replace(b'Domains (without subdomains)',b'Wildcard'),raw+b'fake.example.com\n',raw.replace(b'telemetry.001-studio.com',b'*.example.com')):
            with self.assertRaises(ValueError):parse(changed)
    def test_monitor(self):
        from build.bulk_watch import check
        r,raw,lic,_=load()
        self.assertEqual(check(strict=True,fetch=lambda u:lic if u.endswith('LICENSE') else raw),0)
        self.assertEqual(check(strict=True,fetch=lambda u:lic+b'\n' if u.endswith('LICENSE') else raw),1)
        for pin in (r['sourceUrl'], r['licenseSourceUrl']):
            def wrong_pin(url):
                self.assertIn(url,(r['liveUrl'],r['licenseUrl'],r['sourceUrl'],r['licenseSourceUrl']))
                b=lic if url.endswith('LICENSE') else raw
                return b+b'\n' if url==pin else b
            self.assertEqual(check(strict=True,fetch=wrong_pin),1)
    def test_reviewed_mirror_transport(self):
        from build.bulk import producer_urls
        from build.compat import load as load_compat
        from build.compat_watch import primary_url
        from build.source_gate import pinned_requests
        row,raw,license,_=load()
        compat,projects,_=load_compat()
        alias=compat['equivalent-ads-hagezi-light-hagezi']
        project=projects[row['project']]
        self.assertEqual(producer_urls(row,row['commit'])[:2],(row['sourceUrl'],row['licenseSourceUrl']))
        self.assertEqual(producer_urls(row,'main')[:2],(row['liveUrl'],row['licenseUrl']))
        self.assertEqual(primary_url(alias),row['liveUrl'])
        self.assertEqual(primary_url(alias,row['commit']),row['sourceUrl'])
        urls=dict(pinned_requests('compat'))
        self.assertEqual(urls[row['sourceUrl']],row['sha256'])
        self.assertEqual(urls[row['licenseSourceUrl']],row['licenseSha256'])
        self.assertEqual(urls[project['documentation']],project['documentationSha256'])
        for change in ({'transport':'arbitrary'},{'project':'other/mirror'}):
            with self.assertRaises(ValueError):producer_urls(dict(row,**change),'main')
        with self.assertRaises(ValueError):producer_urls(row,'other-branch')
        with self.assertRaises(ValueError):primary_url(alias,'bad/ref')
if __name__=='__main__':unittest.main()
