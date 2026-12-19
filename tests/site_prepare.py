"""Verify the actual static site builder mirrors only verified AI artifacts."""
import hashlib,json,subprocess,sys,tempfile,unittest
from pathlib import Path as P
class Test(unittest.TestCase):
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
