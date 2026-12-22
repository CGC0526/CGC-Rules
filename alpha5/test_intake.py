import unittest
from .intake import classify,roster
class Intake(unittest.TestCase):
    def test_roster(self):
        self.assertEqual(len(roster()),20)
    def test_holds(self):
        for a,k in [('remove','DOMAIN'),('add','DOMAIN-SUFFIX')]:
            self.assertEqual(classify(a,k,True,False,False),'hold-scope')
        for proof in (False,None,'True'):
            self.assertEqual(classify('add','DOMAIN',proof,False,False),'hold-evidence')
    def test_priority(self):
        self.assertEqual(classify('add','DOMAIN',True,False,True),'hold-priority')
        self.assertEqual(classify('add','DOMAIN',True,True,False),'already-covered')
        self.assertEqual(classify('add','DOMAIN',True,False,False),'manual-review')
