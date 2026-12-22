import os, json, tempfile, unittest
from pathlib import Path
from zipfile import ZipFile
from jsonschema import Draft202012Validator
from .catalog import generate
from .evidence import audit, match

class Intake(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.base=Path(cls.tmp.name)
        cls.root=Path(os.environ['FIXED'])
        cls.package=Path(os.environ['PILOT_ZIP'])

    def test_schema(self):
        schema=json.loads(Path(__file__).with_name('card.schema.json').read_bytes())
        Draft202012Validator.check_schema(schema)
        validator=Draft202012Validator(schema)
        generate(self.root,self.base/'catalog')
        cards=json.loads((self.base/'catalog/cards.json').read_bytes())
        for card in cards:validator.validate(card)
        for field,value in [('outputs',[]),('origins',[]),('manifest','stale'),('capabilities',{'api':{'device':'pass'}})]:
            self.assertFalse(validator.is_valid(dict(next(x for x in cards if x['kind']=='service'),**{field:value})))

    def test_pilot(self):
        out=self.base/'verified'
        audit(self.root,self.package,out)
        for name,count in [('sources',27),('published',385),('candidate49',20),('samples',215)]:
            report=json.loads((out/(name+'.json')).read_bytes())
            self.assertEqual(len(report['records']),count)
            if name=='published':
                self.assertIsNone(report['candidateCommit'])
                self.assertTrue(all(r['正式或候选']=='4.2.0' for r in report['records']))

    def test_corrupt(self):
        dest=self.base/'bad.zip'
        with ZipFile(self.package) as z,ZipFile(dest,'w') as new:
            for n in z.namelist():
                raw=z.read(n)
                if n.startswith('01-'):raw=raw.replace(b'TF01',b'AA01',1)
                new.writestr(n,raw)
        with self.assertRaisesRegex(ValueError,'AA01'):audit(self.root,dest,self.base/'invalid')
        self.assertFalse((self.base/'invalid').exists())

    def test_boundaries(self):
        idx=({('C','x.test'):{'exact'}},{('C','x.test'):{'suffix'}})
        self.assertEqual(match(idx,'C','*.x.test',False),{'suffix'})
        self.assertEqual(match(idx,'C','x.test',False),{'suffix','exact'})
        self.assertFalse(match(idx,'C','notx.test',False))
        self.assertFalse(match(idx,'C','account.apple.com',False))
        self.assertEqual(match(idx,'C','account.apple.com',True),{'apple-account'})
