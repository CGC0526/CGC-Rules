import unittest, tempfile, json, os, copy
from pathlib import Path
from .catalog import generate, validate, PILOT
from .baseline import replay
class Audit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixed=Path(os.environ['FIXED'])
        cls.tmp=tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.out=Path(cls.tmp.name)/'result'
        generate(cls.fixed,cls.out)
        cls.cards=json.loads((cls.out/'cards.json').read_bytes())
        cls.impact=json.loads((cls.out/'impact.json').read_bytes())['roots']
        cls.pilot={c['id']:c for c in json.loads((cls.out/'pilot.json').read_bytes())}
    def test_counts(self):
        self.assertEqual(len({c['id'] for c in self.cards}),1684)
        self.assertEqual(sum(len(c['outputs']) for c in self.cards),14777)
        self.assertEqual(set(self.pilot),set(PILOT))
    def test_impact(self):
        self.assertEqual(len(self.impact['key:@cn-bgp-ip']['outputs']),9)
        self.assertEqual(self.impact['key:@apple-account']['groups'],['apple-family'])
        self.assertEqual(sum(k.startswith('reuse:') for k in self.impact),5)
    def test_unpublished_hosts(self):
        self.assertEqual({x['value'] for x in self.pilot['apple-account']['selectors']},
                         {'appleid.cdn-apple.com','idmsa.apple.com'})
    def test_false_claim(self):
        card=copy.deepcopy(self.pilot['openai'])
        card['capabilities']['api']['device']='verified'
        with self.assertRaises(ValueError):validate(card)
    def test_missing_status(self):
        card=copy.deepcopy(self.pilot['openai'])
        del card['capabilities']['api']['ownership']
        with self.assertRaises(ValueError):validate(card)
    def test_output_guard(self):
        with self.assertRaises(ValueError):generate(self.fixed,self.fixed/'new')
    def test_invalid_manifest(self):
        p=Path(self.tmp.name)
        (p/'manifest.json').write_text('{}')
        with self.assertRaises(ValueError):replay(p)
    def test_reproducible(self):
        other=self.out.with_name('second')
        generate(self.fixed,other)
        for p in self.out.iterdir():self.assertEqual(p.read_bytes(),(other/p.name).read_bytes())
