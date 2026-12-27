"""Synthetic, offline guard tests; no fixture is a real approval or a source rule."""
import copy,json,sys,unittest
from pathlib import Path
sys.path.insert(0,'.')
from build.region_derived import validate,parse_registry,read_registry,REGISTRY,PILOT_LIMIT
from build.region_fallback import CLASSES
from alpha5.derived_gate import compare_reports

M='mainland-regional'; O='overseas-regional'
def proof(url):return dict(url=url,locator='synthetic test fixture',fact='test only; not real evidence')
def item(**changes):
    return dict(type='DOMAIN',host='portal.vendor.example',owner='vendor',ownerSuffix='vendor.example',
                region=M,evidenceId='A4-TEST-E001',priorEvidenceId='B7R02-P-E001',reviewed='2026-12-22',
                hostProof=[proof('https://reference.example/host')],
                regionProof=[proof('https://reference.example/region')],ownership='dedicated-service',
                boundary='synthetic fixture, exact host only',scope='derived-exact-regional',
                status='reviewed-dev') | changes

def sets(main=(),over=()):
    return {k:(None,b'',list(rows)) for k,rows in ((M,main),(O,over))}

class DerivedTests(unittest.TestCase):
    def setUp(self):self.core={'vendor':[('DOMAIN-SUFFIX','vendor.example')]};self.sets=sets()
    def reject(self,entry=None,core=None,base=None,direct=()):
        with self.assertRaises((ValueError,TypeError)):
            validate(self.core if core is None else core,self.sets if base is None else base,[item() if entry is None else entry],direct)

    def test_registry_schema_and_pilot_limit(self):
        _,entries=read_registry()
        self.assertLessEqual(len(entries),PILOT_LIMIT)
        self.assertEqual(parse_registry('{"schema":1,"mode":"pilot","entries":[]}'),[])
        for s in ('{"schema":true,"mode":"pilot","entries":[]}',
                  '{"schema":1,"schema":1,"mode":"pilot","entries":[]}',
                  '{"schema":1,"mode":"unlimited","entries":[]}',
                  json.dumps(dict(schema=1,mode='pilot',entries=[item()]*6))):
            with self.subTest(raw=s),self.assertRaises(ValueError):parse_registry(s)

    def test_valid_exact_and_apex_no_core_change(self):
        before=copy.deepcopy(self.core);base=copy.deepcopy(self.sets)
        self.assertEqual(validate(self.core,self.sets,[item()]),{M:[('DOMAIN','portal.vendor.example')],O:[]})
        self.assertEqual(validate(self.core,self.sets,[item(host='vendor.example')]),{M:[('DOMAIN','vendor.example')],O:[]})
        self.assertEqual(before,self.core);self.assertEqual(base,self.sets)

    def test_exact_only_wrong_owner_suffix_and_shared(self):
        for change in ({'type':'DOMAIN-SUFFIX'},{'host':'*.vendor.example'},{'host':'notvendor.example'},
                       {'host':'vendor.example.invalid'},{'owner':'other'},{'ownerSuffix':'irrelevant.example'},
                       {'ownership':'shared'},{'region':'unknown'},{'status':'conditional'}):
            with self.subTest(change=change):self.reject(item(**change))
        self.reject(item(host='tenant.cloudfront.net',ownerSuffix='cloudfront.net'),
                    core={'vendor':[('DOMAIN-SUFFIX','cloudfront.net')]})
        self.reject(item(owner='auth'),core={'auth':[('DOMAIN-SUFFIX','vendor.example')]})
        self.reject(core={'vendor':[('DOMAIN-SUFFIX','vendor.example'),('DOMAIN-SUFFIX','portal.vendor.example')]})

    def test_existing_same_opposite_direct_and_other_owner(self):
        self.reject(base=sets(main=[('DOMAIN','portal.vendor.example')]))
        self.reject(base=sets(over=[('DOMAIN','portal.vendor.example')]))
        self.reject(base=sets(over=[('DOMAIN-SUFFIX','vendor.example')]))
        self.reject(core={'vendor':[('DOMAIN-SUFFIX','vendor.example'),('DOMAIN','portal.vendor.example')]})
        self.reject(core={'vendor':[('DOMAIN-SUFFIX','vendor.example')],'other':[('DOMAIN-SUFFIX','portal.vendor.example')]})
        self.reject(core={'vendor':[('DOMAIN-SUFFIX','vendor.example')],'other':[('DOMAIN','portal.vendor.example')]})
        self.reject(direct=[dict(host='portal.vendor.example',evidenceId='B7R-DIRECT-E001')])
        self.reject(direct=[dict(host='other.example',evidenceId='A4-TEST-E001')])

    def test_proof_and_duplicate_rejection(self):
        for change in ({'hostProof':[]},{'regionProof':[]},{'regionProof':[proof('https://reference.example/host')]},
                       {'hostProof':[proof('http://reference.example/host')]},{'hostProof':[proof('https://user@reference.example/host')]},
                       {'hostProof':[proof('https://reference.example/host#fragment')]},
                       {'hostProof':[dict(url='https://reference.example/host',locator='',fact='test')]},
                       {'reviewed':'invalid'},{'boundary':''},{'evidenceId':'invalid'},{'priorEvidenceId':'invalid'}):
            with self.subTest(change=change):self.reject(item(**change))
        with self.assertRaises(ValueError):validate(self.core,self.sets,[item(),item()])
        with self.assertRaises(ValueError):validate(self.core,self.sets,[item(),item(host='another.vendor.example',evidenceId='A4-TEST-E002')])

    def test_empty_registry_no_derived_output_or_active_metadata(self):
        # This is a source-only pilot registry; once pilot entries exist, check actual
        # emitted registry/metadata rather than treating the no-op stage as permanent.
        raw,entries=read_registry();dist=Path('dist')
        self.assertTrue((dist/'manifest.json').is_file(),'compile dist before running rendered metadata test')
        m=json.loads((dist/'manifest.json').read_bytes())
        r=dist/REGISTRY
        if not entries:
            self.assertFalse(r.exists());self.assertNotIn(str(REGISTRY),m['files'])
            for k in CLASSES:self.assertNotIn('regionalDerivedSupplement',m['services'][k]['bulk'])
        else:
            from build.compile import digest
            self.assertEqual(r.read_text(),raw)
            self.assertEqual(m['files'][str(REGISTRY)]['sha256'],digest(raw.encode()))
            for k in CLASSES:
                count=sum(x['region']==k for x in entries)
                meta=m['services'][k]['bulk'].get('regionalDerivedSupplement')
                if count:self.assertEqual((meta['rows'],meta['sha256'],meta['type']), (count,digest(raw.encode()),'DOMAIN'))
                else:self.assertIsNone(meta)

    def test_partial_is_not_complete_and_no_regression(self):
        def report(state,t='DOMAIN-SUFFIX'):
            return dict(inputs=[['target','sample','pin']],inputHash='fixture',targetRows=1,
                        rows=[[(t,'vendor.example'),state,None,None]],
                        **{k:int(k==state) for k in ('covered','partial','absent')})
        r=compare_reports(report('absent'),report('partial'),118)
        self.assertEqual(r['completeCoverageGain'],0);self.assertEqual(r['partialCoverageGain'],1)
        with self.assertRaises(ValueError):compare_reports(report('absent'),report('covered'),118)
        with self.assertRaises(ValueError):compare_reports(report('covered'),report('partial'),118)
        with self.assertRaises(ValueError):compare_reports(report('absent'),report('absent'),0)
        self.assertEqual(compare_reports(report('absent','DOMAIN'),report('covered','DOMAIN'),118)['completeCoverageGain'],1)

if __name__=='__main__':unittest.main(verbosity=2)
