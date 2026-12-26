"""R3 dedicated-domain admission: test exact semantics, lineage, format parity and guards."""
import copy,json,sys,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,'.')
from build.compile import load as load_core,formats,digest
from build.region_fallback import load,intersects
from build.region_r3 import read_registry,validate,REGISTRY
from build.coverage_map import Index
M='mainland-regional'; O='overseas-regional'
class R3(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.core=load_core()[0]
        cls.raw,cls.entries=read_registry()
        with patch('build.region_r3.validate',return_value=[]):
            _,cls.base=load(cls.core)
        _,cls.actual=load(cls.core)
        cls.ledger=json.loads(Path('overrides/r3-coverage.json').read_text())
        cls.manifest=json.loads(Path('dist/manifest.json').read_text())
    def test_regional_semantics_and_no_removal(self):
        added=validate(self.core,self.base,self.entries)
        self.assertEqual(self.actual[M][2],self.base[M][2]+added)
        self.assertEqual(self.actual[O][2],self.base[O][2])
        self.assertFalse(intersects(self.actual[M][2],self.actual[O][2]))
        ix=Index(); ix.add(0,M,self.actual[M][2]); ox=Index();ox.add(0,O,self.actual[O][2])
        for e in self.entries:
            h=e['host']
            for p in (h,'sub.'+h):
                self.assertEqual(ix.classify(('DOMAIN',p))[0],'covered')
                self.assertEqual(ox.classify(('DOMAIN',p))[0],'absent')
            for p in ('fake'+h,h+'.invalid'):
                self.assertNotEqual(ix.classify(('DOMAIN',p))[0],'covered')
    def test_provincial_municipal_and_national(self):
        gov=Index();gov.add(0,'government-cn',self.core['government-cn'])
        meet=Index();meet.add(0,'tencent-meeting-cn',self.core['tencent-meeting-cn'])
        for x in self.ledger['records']:
            owner=x['owner']
            if owner:
                ix=Index();ix.add(0,owner,self.core[owner])
                self.assertEqual(ix.classify((x['type'],x['host']))[0],'covered',x['id'])
        self.assertEqual(sum(x['id'].startswith('PROV-') for x in self.ledger['records']),32)
        self.assertEqual(len(self.ledger['cities']),26)
        for c in self.ledger['cities']:
            for h in c['hosts']:
                if h.endswith('.gov.cn'):self.assertEqual(gov.classify(('DOMAIN',h))[0],'covered',h)
        for h in ['fakegov.cn','gov.cn.example.com','evil-gov.cn','qq.com','myqcloud.com','aliyuncs.com','co.uk','app.ah12301.com']:
            self.assertEqual(gov.classify(('DOMAIN',h))[0],'absent')
        for h in ['conn.voovmeeting.com','normal-voov.rtc.qq.com','weixin.qq.com','qq.com','tencent.com','myqcloud.com']:
            self.assertEqual(meet.classify(('DOMAIN',h))[0],'absent')
    def test_closed_admission(self):
        for x in ({'host':'cn'},{'host':'aliyuncs.com'},{'host':'xn--zfr164b'},{'type':'DOMAIN'},{'owner':'any'},{'proof':[]},{'kind':'dedicated-domestic-service'},{'region':O}):
            invalid=copy.deepcopy(self.entries);invalid[0].update(x)
            with self.subTest(x=x),self.assertRaises(ValueError):validate(self.core,self.base,invalid)
        with self.assertRaises(ValueError):validate(self.core,self.base,self.entries[:-1])
        with self.assertRaises(ValueError):validate(self.core,self.base,self.entries+self.entries[:1])
        b=copy.deepcopy(self.base);b[O][2].append(('DOMAIN','www.fake.gov.cn'))
        with self.assertRaises(ValueError):validate(self.core,b,self.entries)
    def test_five_formats(self):
        root=Path('dist'); f=self.manifest['files']
        self.assertEqual(f[str(REGISTRY)]['sha256'],digest(self.raw.encode()))
        self.assertEqual(self.manifest['services'][M]['bulk']['regionalR3Supplement']['rows'],len(self.entries))
        for owner in self.ledger['newServices']:
            for c,fmt,rows,data in formats(self.core[owner]):
                path=f"{c}/{fmt}/{owner}."+('yaml' if c in ('Stash','mihomo') else 'list')
                self.assertEqual((root/path).read_text(),data)
                self.assertEqual(f[path]['count'],len(rows))
        for c,fmt,rows,data in formats(self.actual[M][2]):
            path=f"{c}/{fmt}/{M}."+('yaml' if c in ('Stash','mihomo') else 'list')
            self.assertEqual((root/path).read_text(),data)
            self.assertEqual(f[path]['count'],len(rows))
if __name__=='__main__':unittest.main(verbosity=2)
