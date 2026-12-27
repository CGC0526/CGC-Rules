import json,os,tempfile,unittest
from pathlib import Path
from . import seventh,regional_trial,gap_audit

class Seventh(unittest.TestCase):
    def test_full(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/'review'
            seventh.run(Path(os.environ['FIXED']),Path(os.environ['SEVENTH_ZIP']),
                        Path(os.environ['UPSTREAM_COMPARE']),out)
            receipt=json.loads((out/'combined-receipt.json').read_bytes())
            self.assertEqual((receipt['subscriptions'],receipt['metadata'],receipt['cases']),(99,12,440))
            self.assertEqual(receipt['manifestSha256'],'210b278eedf40f69df7719282191850de4d49e0cc3974bc29ae1d90a3cb65b81')
            self.assertFalse(receipt['publish'])
    def test_regional(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/'region'
            regional_trial.run(Path(os.environ['FIXED']),Path(os.environ['SEVENTH_ZIP']),out)
            r=json.loads((out/'regional-trial.json').read_bytes())
            self.assertEqual(len(r['renderHashes']),18)
            self.assertEqual(len(r['proposals']),12)
            for a in r['reports']:
                if a['region']=='overseas-regional':
                    self.assertEqual((a['limit'],a['fixed']['absent'],a['b6r']['absent'],a['minimalShadow']['absent'],a['all12Shadow']['absent']),(118,108,119,118,108))
                    self.assertFalse(a['originalPass'])
                else:
                    self.assertEqual(a['all12Shadow']['absent'],3)
            self.assertTrue(r['releaseBlocked'])
    def test_existing_gaps(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/'gaps'
            gap_audit.run(Path(os.environ['FIXED']),out)
            r=json.loads((out/'gap-audit.json').read_bytes())
            self.assertEqual(r['counts'],{'cn-label':63,'shared':13,'other':32})
            self.assertEqual(r['types'],{'DOMAIN-SUFFIX':98,'DOMAIN':10})
            self.assertEqual(r['mainland'],{'absent':108})
