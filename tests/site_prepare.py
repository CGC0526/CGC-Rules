"""Verify the actual static site builder mirrors only verified AI artifacts."""
import hashlib,json,subprocess,sys,tempfile,unittest
from pathlib import Path as P
sys.path.insert(0,'web')
from icon_map import resolve
class Test(unittest.TestCase):
    def test_icon_identity(self):
        u='https://raw.githubusercontent.com/CGC0526/CGC-Icons/'+'a'*40+'/icons/abc.png'
        v='https://raw.githubusercontent.com/CGC0526/CGC-Icons/'+'b'*40+'/icons/media.png'
        profile={'services':{'abc-bank':{'iconId':'app-abc','name':'ABC','kind':'product'}},'categories':{'streaming':{'iconId':'media','name':'传媒'}}}
        active={'icons':[{'name':'ABC','url':u},{'name':'传媒','url':v}]}
        sources={'icons':[{'icon_id':'app-abc','name':'ABC','url':u},{'icon_id':'media','name':'传媒','url':v}]}
        m={'services':{'abc':{},'abc-bank':{},'streaming':{'members':['abc']},'unknown':{}}}
        d={'ids':{'abc':{'primaryCategory':'streaming'}},'categories':{'streaming':'海外媒体'}}
        links,meta=resolve(m,d,active,sources,profile)
        self.assertEqual(links,{'abc':v,'abc-bank':u,'streaming':v})
        self.assertEqual(meta['abc']['kind'],'category')
        self.assertEqual(meta['abc-bank']['kind'],'product')
        self.assertEqual(meta['unknown']['kind'],'initial')
        # The stale binding must not resolve to an identically named, different icon ID.
        sources['icons'][0]['icon_id']='other'
        links,meta=resolve(m,d,active,sources,profile)
        self.assertNotIn('abc-bank',links)

    def test_verified_ai_mirror(self):
        with tempfile.TemporaryDirectory() as d:
            src=P(d)/'product';dst=P(d)/'site';src.mkdir()
            files={'provenance.json':'[]','ai/catalog.json':'{}','ai/domains.json':'{}','ai/details/a.json':'{}'}
            manifest={'services':{},'files':{}}
            for name,body in files.items():
                f=src/name;f.parent.mkdir(parents=True,exist_ok=True);f.write_text(body)
                manifest['files'][name]={'sha256':hashlib.sha256(f.read_bytes()).hexdigest()}
            (src/'manifest.json').write_text(json.dumps(manifest))
            cmd=[sys.executable,'web/prepare.py',str(src),'a'*40,str(dst)]
            subprocess.run(cmd,check=True,capture_output=True)
            self.assertTrue(json.loads((dst/'release.json').read_text())['aiMirror'])
            for path in files:
                self.assertEqual((src/path).read_bytes(),(dst/path).read_bytes())
            before={str(p.relative_to(dst)):p.read_bytes() for p in dst.rglob('*') if p.is_file()}
            (src/'ai/details/a.json').write_text('corrupted')
            failed=subprocess.run(cmd,capture_output=True)
            self.assertNotEqual(failed.returncode,0)
            self.assertIn(b'AI digest',failed.stderr)
            self.assertEqual({str(p.relative_to(dst)):p.read_bytes() for p in dst.rglob('*') if p.is_file()},before)
if __name__=='__main__':unittest.main()
