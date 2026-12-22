import unittest
from .impact import closure
class Impact(unittest.TestCase):
    def test_nested(self):
        m={'a':{},'b':{'members':['a','c']},'c':{'members':['b']},'d':{'members':['e']}}
        self.assertEqual(closure(m,'a'),{'a','b','c'})
        self.assertEqual(closure(m,'d'),{'d'})
