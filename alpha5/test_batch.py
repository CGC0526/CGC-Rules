import copy,json,os,unittest
from pathlib import Path
from unittest.mock import patch
from . import batch

class FixedBatch(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root=Path(os.environ['FIXED'])
        cls.m=batch.replay(cls.root)[0]
        cls.tables=batch.read_tables(Path(os.environ['SECOND_ZIP']).read_bytes())
        cls.ids=set(Path('alpha5/second.txt').read_text().splitlines())
        cls.order=json.loads(Path('profiles/order.json').read_bytes())
        hosts={t for r in cls.tables[2]+cls.tables[0] for t in batch.tails(r.get('输入',r.get('主机')))}
        cls.idx=batch.index(cls.root,cls.m,hosts)
    def check_rows(self,tables):
        with patch.object(batch,'index',return_value=self.idx):
            return batch.validate(self.root,self.m,self.order,self.ids,tables)
    def test_fixed(self):
        report=self.check_rows(self.tables)
        self.assertEqual(len(report),14)
        self.assertEqual(sum(x['samples'] for x in report.values()),925)
        self.assertIn('privacy',report['tracking-sohu']['comparableMatches']['Surge'])
    def test_missing(self):
        bad=copy.deepcopy(self.tables)
        bad[2].pop()
        with self.assertRaises(ValueError):self.check_rows(bad)
    def test_forged(self):
        for i,k,v in [(0,'证据ID','missing'),(2,'版本','candidate'),(2,'真实设备','pass'),
                      (2,'推荐格式路径','wrong'),(2,'参考顺序首命中','wrong'),(2,'单集预期','False')]:
            with self.subTest(k=k):
                bad=copy.deepcopy(self.tables)
                bad[i][0][k]=v
                with self.assertRaises(ValueError):self.check_rows(bad)
    def test_duplicate(self):
        bad=copy.deepcopy(self.tables)
        bad[1].append(bad[1][0])
        with self.assertRaises(ValueError):self.check_rows(bad)
