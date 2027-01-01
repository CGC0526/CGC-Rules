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
        from unittest.mock import patch
        r,raw,lic,values=load()
        # Legacy observer remains supported; dual observer is tested separately.
        r.pop('authority',None)
        context=patch('build.bulk_watch.load',return_value=(r,raw,lic,values))
        context.start();self.addCleanup(context.stop)
        self.assertEqual(check(strict=True,fetch=lambda u:lic if u.endswith('LICENSE') else raw),0)
        self.assertEqual(check(strict=True,fetch=lambda u:lic+b'\n' if u.endswith('LICENSE') else raw),1)
        for pin in (r['sourceUrl'], r['licenseSourceUrl']):
            def wrong_pin(url):
                self.assertIn(url,(r['liveUrl'],r['licenseUrl'],r['sourceUrl'],r['licenseSourceUrl']))
                b=lic if url.endswith('LICENSE') else raw
                return b+b'\n' if url==pin else b
            self.assertEqual(check(strict=True,fetch=wrong_pin),1)
    def test_dual_fixed_live_and_fail_closed(self):
        from build import hagezi as h
        from build.bulk_watch import check
        from unittest.mock import patch
        from contextlib import ExitStack
        import copy
        row,raw,lic,values=load()
        self.assertIn('authority',row)
        row=copy.deepcopy(row)
        replacement=b'old --> new\n'+b''.join(str(i).encode()+b'a --> '+str(i).encode()+b'b\n' for i in range(10))
        doc=b'| 10 | [Link](https://cdn.jsdelivr.net/gh/hagezi/dns-blocklists@latest/wildcard/light.txt) |\nRights and old graph\n'
        graph=b'approved old graph\n'
        mirrored=doc.replace(b'old',b'new'); mg=graph.replace(b'old',b'new')
        ml=lic.replace(b'<year>  <name of author>',b'2026  Gerd')
        p,m=row['authority']['primary'],row['authority']['mirror']
        p.update(readmeSha256=h.sha(doc),sourcesSha256=h.sha(graph))
        m.update(readmeSha256=h.sha(mirrored),sourcesSha256=h.sha(mg),replaceSha256=h.sha(replacement))
        urls={}
        for rev,mrev in ((row['commit'],m['commit']),('main','main')):
            g=h.PRIMARY+rev+'/'
            l=h.MIRROR+mrev+'/'
            urls.update({g+h.DATA:raw,g+'LICENSE':lic,g+'README.md':doc,g+'sources.md':graph,
                         l+h.MIRROR_DATA:raw,l+'LICENSE':ml,l+'README.md':mirrored,l+'sources.md':mg,l+'replace.txt':replacement})
        urls[h.GH_API]=json.dumps(dict(id=485261484,full_name=h.PROJECT,owner=dict(id=104343908,login='hagezi'),
            default_branch='main',license=dict(spdx_id='GPL-3.0'),fork=False,archived=False)).encode()
        urls[h.GL_API]=json.dumps(dict(id=81111619,path_with_namespace='hagezi/mirror',
            namespace=dict(id=53554079,path='hagezi',kind='user'),default_branch='main',visibility='public',
            web_url='https://gitlab.com/hagezi/mirror')).encode()
        with ExitStack() as stack:
            for k,v in dict(REPLACE=h.sha(replacement),GRAPH=h.sha(graph),MIRROR_GRAPH=h.sha(mg),
                            README_SEMANTIC=h.doc_digest(doc)).items():
                stack.enter_context(patch.object(h,k,v))
            stack.enter_context(patch('build.bulk_watch.load',return_value=(row,raw,lic,values)))
            self.assertEqual(check(strict=True,fetch=urls.__getitem__),0)
            for url in urls:
                bad=dict(urls);bad[url]+=b' corrupt'
                with self.subTest(url=url):
                    self.assertEqual(check(strict=True,fetch=bad.__getitem__),1)
                    del bad[url]
                    self.assertEqual(check(strict=True,fetch=bad.__getitem__),1)
            cosmetic=dict(urls)
            for base,body in ((h.PRIMARY,doc),(h.MIRROR,mirrored)):
                cosmetic[base+'main/README.md']=body.replace(b'| 10 |',b'| 11 |')
            self.assertEqual(check(strict=True,fetch=cosmetic.__getitem__),0)
            drift=dict(urls)
            for url in (h.PRIMARY+'main/'+h.DATA,h.MIRROR+'main/'+h.MIRROR_DATA):
                drift[url]=raw.replace(b'# Version: ',b'# Version: next-')
            self.assertEqual(check(strict=True,fetch=drift.__getitem__),1)
            self.assertEqual(check(strict=True,stage=True,fetch=drift.__getitem__),1)
            for key,value in (('sourceUrl',row['sourceUrl'].replace('raw.githubusercontent.com','raw.githubusercontent.com.evil.example')),
                              ('licenseSha256','0'*64),('transport','gitlab-official-mirror')):
                with self.assertRaises(ValueError):h.validate_lock(dict(row,**{key:value}))
            changed=copy.deepcopy(row);changed['authority']['mirror']['sourcesSha256']='0'*64
            with self.assertRaises(ValueError):h.validate_lock(changed)
            for digit in ('a','b'):
                newer=copy.deepcopy(row)
                newraw=raw.replace(b'# Version: ',('# Version: '+digit+'-').encode())
                newer.update(commit=digit*40,sha256=h.sha(newraw),
                             sourceUrl=h.PRIMARY+digit*40+'/'+h.DATA,
                             licenseSourceUrl=h.PRIMARY+digit*40+'/LICENSE')
                newer['authority']['mirror']['commit']=('c' if digit=='a' else 'd')*40
                newurls=dict(urls)
                for src,dst in ((h.PRIMARY+row['commit']+'/',h.PRIMARY+newer['commit']+'/'),
                                (h.MIRROR+m['commit']+'/',h.MIRROR+newer['authority']['mirror']['commit']+'/')):
                    for url,body in urls.items():
                        if url.startswith(src):newurls[dst+url.removeprefix(src)]=newraw if url.endswith(h.DATA) else body
                self.assertEqual(h.verify(newer,newraw,lic,newurls.__getitem__,'fixed'),newraw)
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
