import unittest
from .trace import trace,TRIAL

class Order(unittest.TestCase):
    def test_order(self):
        for h,n,w in [('s.mzstatic.com','apple-cn-cdn','apple-cdn'),
                      ('hamivideo.hinet.net','hamivideo','hinet'),
                      ('track.sohu.com','tracking-sohu','sohu')]:
            idx=({('Surge',h):{n}},{('Surge',h.split('.',1)[1]):{w}})
            for order in ([n,w],[w,n]):
                self.assertEqual(trace(idx,'Surge',h.upper()+'.',order)['ranked'],order)
            self.assertIsNone(trace(idx,'Loon',h,[n,w])['first'])
            self.assertEqual(trace(idx,'Surge',h,[])['outside'],sorted([n,w]))
    def test_trial(self):
        for h,k in TRIAL.items():
            for name,want in [(h,k),('sub.'+h,None),(h+'.invalid',None)]:
                self.assertEqual(trace(({},{}),'Surge',name,[k],TRIAL)['first'],want)
    def test_invalid(self):
        for h in ['*.com','a..com','-a.com','']:
            with self.assertRaises(ValueError):trace(({},{}),'Surge',h,[])
