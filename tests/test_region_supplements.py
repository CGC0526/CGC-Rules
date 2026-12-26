"""Regression tests for independent regional supplements (no network)."""
import copy,json,sys,unittest
from pathlib import Path
sys.path.insert(0,'.')
from build.region_fallback import load,intersects,SHARED
from build.region_supplements import read_registry,validate,REGISTRY
from build.coverage_map import Index

class RegionalSupplements(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _,cls.entries=read_registry()
        if not cls.entries:
            raise AssertionError('dev regional registry missing or empty')
        from build.compile import load as load_core
        cls.core=load_core()[0]
        from unittest.mock import patch
        with patch('build.region_supplements.read_registry',return_value=(None,[])), \
             patch('build.region_derived.read_registry',return_value=('',[])), \
             patch('build.region_r3.validate',return_value=[]):
            _,cls.base=load(cls.core)

    def test_exact_rows_and_boundaries(self):
        additions=validate(self.core,self.base,self.entries)
        # Direct-mode legacy behavior must remain isolated from future derived entries.
        from unittest.mock import patch
        with patch('build.region_derived.read_registry',return_value=('',[])), \
             patch('build.region_r3.validate',return_value=[]):
            _,actual=load(self.core)
        indexes={}
        bases={}
        for k,(_,_,rows) in actual.items():
            self.assertEqual(rows,self.base[k][2]+additions[k])
            idx=Index();idx.add(0,k,rows);indexes[k]=idx
            idx=Index();idx.add(0,k,self.base[k][2]);bases[k]=idx
        self.assertFalse(intersects(actual['mainland-regional'][2],actual['overseas-regional'][2]))
        for r in self.entries:
            h=r['host']
            for k,idx in indexes.items():
                self.assertEqual(idx.classify(('DOMAIN',h))[0],'covered' if k==r['region'] else 'absent')
                for n in ('sub.'+h,'not'+h,h+'.invalid',h.split('.',1)[1]):
                    self.assertEqual(idx.classify(('DOMAIN',n))[0],bases[k].classify(('DOMAIN',n))[0])

    def test_reject_invalid_entries(self):
        entry=self.entries[0]
        other=next(k for k in self.base if k!=entry['region'])
        for change in ({'type':'DOMAIN-SUFFIX'},{'region':other},{'owner':'not-a-service'},
                       {'ownerRoot':'other.invalid'},{'reviewed':'invalid'},
                       {'proof':['http://invalid.example','https://example.com']},
                       {'proof':['https://example.com']},{'basis':''},{'status':'unreviewed'},
                       {'host':'*.example.com'}):
            with self.subTest(change=change),self.assertRaises((ValueError,TypeError)):
                validate(self.core,self.base,[dict(entry,**change)])
        with self.assertRaises(ValueError):
            validate(self.core,self.base,[entry,entry])
        h='tenant.'+SHARED[0]
        core=copy.deepcopy(self.core);core[entry['owner']].append(('DOMAIN',h))
        with self.assertRaises(ValueError):
            validate(core,self.base,[dict(entry,host=h)])

    def test_rendered_registry_and_metadata(self):
        from build.compile import digest
        root=Path('dist')
        raw=REGISTRY.read_bytes()
        self.assertEqual((root/REGISTRY).read_bytes(),raw)
        manifest=json.loads((root/'manifest.json').read_bytes())
        self.assertEqual(manifest['files'][str(REGISTRY)]['sha256'],digest(raw))
        for region in self.base:
            count=sum(x['region']==region for x in self.entries)
            bulk=manifest['services'][region]['bulk']
            if not count:
                self.assertNotIn('regionalSupplement',bulk)
                continue
            r=bulk['regionalSupplement']
            self.assertEqual(r['rows'],count)
            self.assertEqual(r['sha256'],digest(raw))
            self.assertEqual(r['path'],str(REGISTRY))
            self.assertEqual(r['type'],'DOMAIN')
            self.assertEqual(r['status'],'reviewed-dev')

if __name__=='__main__':
    unittest.main(verbosity=2)
