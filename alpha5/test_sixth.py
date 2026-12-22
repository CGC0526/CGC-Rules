import io,json,os,tempfile,unittest,zipfile
from pathlib import Path
from .catalog import PILOT
from . import sixth,delta,batch

class Sixth(unittest.TestCase):
    def test_roster(self):
        prior=set(PILOT).union(*(Path('alpha5/'+x+'.txt').read_text().splitlines()
                                for x in ('second','third','fourth','fifth','sixth')))
        ids=Path('alpha5/seventh.txt').read_text().splitlines()
        self.assertEqual(len(prior),91)
        self.assertEqual(len(set(ids)),len(ids))
        self.assertEqual(len(ids),20)
        self.assertTrue(prior.isdisjoint(ids))
    def test_full_review(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/'review'
            sixth.run(Path(os.environ['FIXED']),Path(os.environ['SIXTH_ZIP']),
                      Path(os.environ['UPSTREAM_COMPARE']),out)
            report=json.loads((out/'b5r.json').read_bytes())
            self.assertEqual((report['subscriptionHashes'],len(report['metadataHashes']),report['cases']),(54,8,260))
            self.assertFalse(report['publish'])
    def test_combined_trial(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/'trial'
            delta.run(Path(os.environ['FIXED']),Path('alpha5/combined-trial.json'),out)
            r=json.loads((out/'delta.json').read_bytes())
            self.assertEqual((r['canonical'],r['aliases'],len(r['traces'])),(90,9,270))
            self.assertEqual(sum(x['first']!=x['trialFirst'] for x in r['traces']),60)
            self.assertFalse(r['publish'])
    def test_unregistered_archive_member(self):
        buf=io.BytesIO()
        with zipfile.ZipFile(buf,'w') as z:
            with zipfile.ZipFile(os.environ['SIXTH_ZIP']) as old:
                for n in old.namelist():z.writestr(n,old.read(n))
            z.writestr('unregistered.txt','unexpected')
        with self.assertRaisesRegex(ValueError,'unregistered files'):
            batch.read_tables(buf.getvalue())
