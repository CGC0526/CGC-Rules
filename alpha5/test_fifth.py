import json,os,tempfile,unittest
from pathlib import Path
from .fifth import source_delta
from .delta import only_inserted,run
from .catalog import PILOT

class Fifth(unittest.TestCase):
    def test_sixth_roster(self):
        prior=set(PILOT).union(*(Path('alpha5/'+b+'.txt').read_text().splitlines()
                                 for b in ('second','third','fourth','fifth')))
        ids=Path('alpha5/sixth.txt').read_text().splitlines()
        self.assertEqual(len(prior),71)
        self.assertEqual(len(set(ids)),len(ids))
        self.assertEqual(len(ids),20)
        self.assertTrue(prior.isdisjoint(ids))
    def test_rename_and_license(self):
        lock={'commit':'old','project':'p'}
        m={'a':{'profile':{'sources':{'a':'old'}}},'b':{'profile':{'sources':{'b':'old'}}}}
        c={'repository_full_name':'p','base':'old','head':'new','status':'ahead',
           'ahead_by':1,'behind_by':0,'merge_base_commit':{'sha':'old'},
           'files':[{'filename':'data/b','previous_filename':'data/a'},{'filename':'LICENSE'}]}
        r=source_delta(m,lock,c)
        self.assertEqual(r['direct'],['a','b'])
        self.assertTrue(r['licenseChanged'])
        for mod in [{'too_large':True},{'status':'diverged'},{'files':[]}]:
            with self.assertRaises(ValueError):source_delta(m,lock,dict(c,**mod))
    def test_insert(self):
        self.assertEqual(only_inserted('a\nb\n','a\nc\nb\n',['c\n']),['c\n'])
        for candidate in ('b\nc\na\n','a\nc\n','a\nc\nb\nc\n'):
            with self.assertRaises(ValueError):only_inserted('a\nb\n',candidate,['c\n'])
    def test_trial(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/'out'
            run(Path(os.environ['FIXED']),Path('alpha5/fifth-trial.json'),out)
            r=json.loads((out/'delta.json').read_bytes())
            self.assertEqual((r['canonical'],r['aliases'],len(r['traces'])),(45,9,220))
            self.assertEqual(sum(x['first']!=x['trialFirst'] for x in r['traces']),50)
            self.assertFalse(r['publish'])
